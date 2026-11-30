import os
import pytest
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.test import TestCase
from rest_framework.test import APIClient
from apps.authentication.models import Hospital, User, HospitalMembership, Role
from apps.authentication.auth_backend import hash_password, create_access_token
from apps.datasets.models import Dataset, SourceType
from apps.datasets.importers import parse_dataset_file
from apps.datasets.profiling import profile_dataset
from apps.datasets.privacy_scanner import scan_privacy
from apps.datasets.mapping import map_columns
from apps.datasets.validators import validate_dataset_quality
from apps.datasets.services import analyze_dataset_capabilities
from apps.hospital.models import Patient, Bed, Doctor, Resource
from apps.safety.engine import ensure_core_safety_rules, evaluate_vitals_threshold_bypass
from apps.reinforcement_learning.q_learning import train_rl, encode_state, best_action
from apps.explainability.explanation_service import generate_explanation
from apps.experiments.services import run_full_assessment


class MediOrchestrAITestCase(TestCase):
    def setUp(self):
        ensure_core_safety_rules()
        self.hospital = Hospital.objects.create(hospital_code="HOSP-TEST", name="Test Research Hospital")
        self.user = User.objects.create(email="test@hospital.com", full_name="Test User", hashed_password=hash_password("Password123!"))
        self.membership = HospitalMembership.objects.create(hospital=self.hospital, user=self.user, role=Role.HOSPITAL_ADMIN)
        self.token = create_access_token(self.user.id, self.hospital.id, Role.HOSPITAL_ADMIN)

        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")

    def test_tenant_isolation(self):
        hosp2 = Hospital.objects.create(hospital_code="HOSP-2", name="Hospital B")
        p2 = Patient.objects.create(hospital=hosp2, public_patient_code="PAT-OTHER", department="ICU")

        res = self.client.get(f"/api/patients/{p2.id}")
        self.assertEqual(res.status_code, 404)

    def test_column_mapping_and_privacy_scanner(self):
        cols = ["subject_id", "anchor_age", "hr", "o2_sat", "patient_name", "email"]
        sample_rows = [
            {"subject_id": "P1", "anchor_age": 70, "hr": 120, "o2_sat": 88, "patient_name": "Alice Doe", "email": "alice@example.com"}
        ]

        privacy = scan_privacy(cols, sample_rows)
        self.assertEqual(privacy["classification"], "POTENTIALLY_SENSITIVE")
        self.assertGreaterEqual(privacy["sensitive_columns_count"], 2)

        mappings = map_columns(cols, sample_rows)
        mapped_dict = {m["source_column"]: m["normalized_field"] for m in mappings if m["normalized_field"]}
        self.assertEqual(mapped_dict.get("hr"), "heart_rate")
        self.assertEqual(mapped_dict.get("o2_sat"), "spo2")
        self.assertEqual(mapped_dict.get("anchor_age"), "age")

        capabilities = analyze_dataset_capabilities(mappings)
        self.assertEqual(capabilities["capabilities"]["triage"]["status"], "FULLY_SUPPORTED")

    def test_data_quality_validator(self):
        cols = ["patient_id", "heart_rate", "spo2"]
        rows = [
            {"patient_id": "P1", "heart_rate": 110, "spo2": 95},
            {"patient_id": "P2", "heart_rate": 120, "spo2": 15},  # physiological outlier
            {"patient_id": "P1", "heart_rate": 110, "spo2": 95},  # duplicate row
        ]
        mappings = map_columns(cols, rows)
        quality = validate_dataset_quality(cols, rows, mappings)

        self.assertGreater(quality["duplicates_pct"], 0)
        self.assertGreater(quality["invalid_values_pct"], 0)

    def test_agent_pipeline_and_safety_engine(self):
        bed = Bed.objects.create(hospital=self.hospital, public_bed_code="BED-ICU-1", department="ICU", status="AVAILABLE")
        doc = Doctor.objects.create(hospital=self.hospital, display_name="Dr. Smith", specialty="Critical Care", department="ICU")
        res = Resource.objects.create(hospital=self.hospital, resource_type="OXYGEN", available_quantity=10, critical_threshold=2)

        patient = Patient.objects.create(
            hospital=self.hospital,
            public_patient_code="PAT-99",
            department="ICU",
            heart_rate=125,
            spo2=88,  # Critical SpO2 < 92% -> SR-009 override
            emergency_status=True,
        )

        result = run_full_assessment(self.hospital.id, patient, user_id=self.user.id)
        self.assertEqual(result["patient"].priority, "P1")
        self.assertEqual(len(result["decisions"]), 5)
        self.assertTrue(any(ev["stage"] == "TRIAGE" for ev in result["safety_events"]))

    def test_rl_engine_training(self):
        q_table = {}
        res = train_rl(q_table, episodes=10, steps_per_episode=5, seed=42)
        self.assertEqual(len(res["reward_history"]), 10)
        self.assertGreater(len(q_table), 0)

        action, confidence = best_action(q_table, "1-1-1-1-1")
        self.assertIn(action, ["PRIORITIZE_QUEUE", "CHOOSE_ALLOCATION_STRATEGY", "RESERVE_RESOURCE", "REASSIGN_CAPACITY", "ESCALATE"])

    def test_xai_explanation_generation(self):
        exp = generate_explanation(
            agent_type="TRIAGE",
            reasons=["SpO2 critically low (88%) -> +40", "Heart rate moderately abnormal (115 bpm) -> +10"],
            confidence=0.85,
            proposed_action={"severity_score": 50.0, "priority": "P2"}
        )
        self.assertEqual(exp["method"], "RULE_BASED_FACTORS")
        self.assertEqual(len(exp["feature_contributions"]), 2)
        self.assertIn("SpO2", exp["natural_language_summary"])
