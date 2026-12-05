import json
from datetime import timedelta
from io import BytesIO
from unittest.mock import ANY, patch

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.signing import Signer
from django.db import IntegrityError

from hexa.core.test import GraphQLTestCase
from hexa.files import storage
from hexa.pipelines.models import (
    Pipeline,
    PipelineRunState,
    PipelineRunTrigger,
    PipelineVersion,
)
from hexa.user_management.models import (
    Organization,
    OrganizationMembership,
    OrganizationMembershipRole,
    User,
)
from hexa.workspaces.models import (
    WorkspaceMembership,
    WorkspaceMembershipRole,
)
from hexa.workspaces.tests.testutils import create_workspace

from ...metadata.models import MetadataAttribute
from ...metadata.tests.testutils import encode_base_64
from ..models import (
    Dataset,
    DatasetFileSample,
    DatasetLink,
    DatasetVersion,
    DatasetVersionFile,
    DatasetVisibility,
)
from .testutils import DatasetTestMixin


class DatasetTest(GraphQLTestCase, DatasetTestMixin):
    def test_create_dataset(self):
        superuser = self.create_user(
            "serena@blsq.org",
            is_superuser=True,
        )

        workspace = self.create_workspace(
            superuser,
            name="My Workspace",
            description="Test workspace",
        )

        self.client.force_login(superuser)
        r = self.run_query(
            """
            mutation CreateDataset ($input: CreateDatasetInput!) {
                createDataset(input: $input) {
                    dataset {
                        name
                        description
                        workspace {
                            slug
                        }
                    }
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": workspace.slug,
                    "name": "My dataset",
                    "description": "Description of dataset",
                }
            },
        )

        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "dataset": {
                    "name": "My dataset",
                    "description": "Description of dataset",
                    "workspace": {"slug": workspace.slug},
                },
            },
            r["data"]["createDataset"],
        )

    def test_create_dataset_unauthorized(self):
        superuser = self.create_user(
            "serena@blsq.org",
            is_superuser=True,
        )
        non_workspace_member = self.create_user("user@blsq.org")

        workspace = self.create_workspace(
            superuser,
            name="My Workspace",
            description="Test workspace",
        )

        self.client.force_login(non_workspace_member)
        r = self.run_query(
            """
            mutation CreateDataset ($input: CreateDatasetInput!) {
                createDataset(input: $input) {
                    dataset {
                        id
                    }
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": workspace.slug,
                    "name": "My dataset",
                    "description": "Description of dataset",
                }
            },
        )

        self.assertEqual(
            {
                "success": False,
                "errors": ["WORKSPACE_NOT_FOUND"],
                "dataset": None,
            },
            r["data"]["createDataset"],
        )

    def test_create_dataset_by_viewer(self):
        superuser = self.create_user(
            "serena@blsq.org",
            is_superuser=True,
        )

        workspace = self.create_workspace(
            superuser,
            name="My Workspace",
            description="Test workspace",
        )

        viewer = self.create_user("user@blsq.org")
        self.join_workspace(viewer, workspace, WorkspaceMembershipRole.VIEWER)

        self.client.force_login(viewer)
        r = self.run_query(
            """
            mutation CreateDataset ($input: CreateDatasetInput!) {
                createDataset(input: $input) {
                    dataset {
                        id
                    }
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": workspace.slug,
                    "name": "My dataset",
                    "description": "Description of dataset",
                }
            },
        )

        self.assertEqual(
            {
                "success": False,
                "errors": ["PERMISSION_DENIED"],
                "dataset": None,
            },
            r["data"]["createDataset"],
        )

    def test_create_dataset_with_version_and_files(self):
        storage.reset()
        storage.create_bucket(settings.WORKSPACE_DATASETS_BUCKET)

        superuser = self.create_user("superuser@blsq.org", is_superuser=True)
        workspace = self.create_workspace(superuser, "Workspace", "Description")

        self.client.force_login(superuser)
        r = self.run_query(
            """
            mutation CreateDataset ($input: CreateDatasetInput!) {
                createDataset(input: $input) {
                    success
                    errors
                    dataset {
                        id
                        slug
                        name
                    }
                }
            }
            """,
            {
                "input": {
                    "workspaceSlug": workspace.slug,
                    "name": "Full Dataset",
                    "description": "Created with version and files",
                    "files": [
                        {
                            "uri": "data.csv",
                            "contentType": "text/csv",
                            "content": "a,b\n1,2",
                        },
                    ],
                }
            },
        )
        result = r["data"]["createDataset"]
        self.assertTrue(result["success"])
        self.assertEqual(result["dataset"]["name"], "Full Dataset")

        dataset = Dataset.objects.get(id=result["dataset"]["id"])
        version = DatasetVersion.objects.get(dataset=dataset, name="v1")
        self.assertEqual(
            DatasetVersionFile.objects.filter(dataset_version=version).count(), 1
        )

        full_uri = version.get_full_uri("data.csv")
        blob = storage.get_bucket_object(settings.WORKSPACE_DATASETS_BUCKET, full_uri)
        self.assertIsNotNone(blob)

    def test_update_dataset(self):
        superuser = self.create_user("superuser@blsq.com", is_superuser=True)
        user = self.create_user("user@blsq.com")
        workspace = self.create_workspace(superuser, "My Workspace", "Test workspace")
        membership = self.join_workspace(
            user, workspace, WorkspaceMembershipRole.VIEWER
        )

        dataset = self.create_dataset(
            superuser, workspace, "My dataset", "Description of dataset"
        )
        self.client.force_login(user)
        self.run_query(
            """
            mutation UpdateDataset ($input: UpdateDatasetInput!) {
                updateDataset(input: $input) {
                    dataset {
                        name
                        description
                    }
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "datasetId": str(dataset.id),
                    "name": "My dataset updated",
                    "description": "Description of dataset updated",
                }
            },
        )
        # Viewer cannot update dataset
        dataset.refresh_from_db()
        self.assertEqual(dataset.name, "My dataset")
        self.assertEqual(dataset.description, "Description of dataset")

        # Editor can update dataset
        membership.role = WorkspaceMembershipRole.EDITOR
        membership.save()

        self.run_query(
            """
            mutation UpdateDataset ($input: UpdateDatasetInput!) {
                updateDataset(input: $input) {
                    dataset {
                        name
                        description
                    }
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "datasetId": str(dataset.id),
                    "name": "My dataset updated",
                    "description": "Description of dataset updated",
                }
            },
        )
        dataset.refresh_from_db()
        self.assertEqual(dataset.name, "My dataset updated")
        self.assertEqual(dataset.description, "Description of dataset updated")

    def test_delete_dataset(self):
        superuser = self.create_user("superuser@blsq.com", is_superuser=True)
        user = self.create_user("user@blsq.com")
        workspace = self.create_workspace(superuser, "My Workspace", "Test workspace")
        membership = self.join_workspace(
            user, workspace, WorkspaceMembershipRole.VIEWER
        )

        dataset = self.create_dataset(
            superuser, workspace, "My dataset", "Description of dataset"
        )
        self.client.force_login(user)
        r = self.run_query(
            """
            mutation DeleteDataset ($input: DeleteDatasetInput!) {
                deleteDataset(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "id": str(dataset.id),
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"]},
            r["data"]["deleteDataset"],
        )

        membership.role = WorkspaceMembershipRole.EDITOR
        membership.save()
        r = self.run_query(
            """
            mutation DeleteDataset ($input: DeleteDatasetInput!) {
                deleteDataset(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "id": str(dataset.id),
                }
            },
        )
        self.assertEqual(
            {"success": True, "errors": []},
            r["data"]["deleteDataset"],
        )
        self.assertFalse(Dataset.objects.filter(id=dataset.id).exists())

    def test_workspace_datasets(self):
        superuser = self.create_user("superuser@blsq.com", is_superuser=True)
        user = self.create_user("user@blsq.com")
        workspace = self.create_workspace(superuser, "My Workspace", "Test workspace")
        self.join_workspace(user, workspace, WorkspaceMembershipRole.VIEWER)

        dataset_1 = self.create_dataset(
            superuser, workspace, "My dataset", "Description of dataset"
        )
        dataset_2 = self.create_dataset(
            superuser, workspace, "My dataset 2", "Description of dataset 2"
        )

        self.client.force_login(user)
        r = self.run_query(
            """
            query WorkspaceDatasets ($workspaceSlug: String!) {
                workspace (slug: $workspaceSlug) {
                    datasets {
                        items {
                            dataset {
                                id
                            }
                        }
                        
                    }
                }
            }
            """,
            {"workspaceSlug": workspace.slug},
        )

        self.assertEqual(
            {
                "workspace": {
                    "datasets": {
                        "items": [
                            {"dataset": {"id": str(dataset_2.id)}},
                            {"dataset": {"id": str(dataset_1.id)}},
                        ]
                    }
                }
            },
            r["data"],
        )

    def test_latest_version_with_prefetch(self):
        """
        Test that latest_version property returns the most recent version
        """
        superuser = self.create_user("superuser@blsq.com", is_superuser=True)
        workspace = self.create_workspace(superuser, "My Workspace", "Test workspace")
        dataset = self.create_dataset(
            superuser, workspace, "My dataset", "Description of dataset"
        )

        self.create_dataset_version(superuser, dataset=dataset, name="Version 1")
        version_2 = self.create_dataset_version(
            superuser, dataset=dataset, name="Version 2"
        )
        version_3 = self.create_dataset_version(
            superuser, dataset=dataset, name="Version 3"
        )
        version_2.created_at = version_3.created_at + timedelta(minutes=1)
        version_2.save()

        dataset_prefetched = (
            Dataset.objects.filter(id=dataset.id).prefetch_related("versions").first()
        )

        self.assertEqual(dataset_prefetched.latest_version.id, version_2.id)
        self.assertEqual(dataset_prefetched.latest_version.name, "Version 2")

        dataset_no_prefetch = Dataset.objects.get(id=dataset.id)
        self.assertEqual(dataset_no_prefetch.latest_version.id, version_2.id)


class DatasetVersionTest(GraphQLTestCase, DatasetTestMixin):
    @classmethod
    def setUpTestData(cls):
        storage.reset()
        storage.create_bucket(settings.WORKSPACE_DATASETS_BUCKET)

    def test_create_dataset_version(self):
        superuser = self.create_user("superuser@blsq.com", is_superuser=True)

        workspace = self.create_workspace(superuser, "Workspace", "Description")
        dataset = self.create_dataset(
            superuser, workspace, "Dataset", "Dataset's description"
        )

        self.client.force_login(superuser)
        r = self.run_query(
            """
            mutation CreateDatasetVersion ($input: CreateDatasetVersionInput!) {
                createDatasetVersion(input: $input) {
                    success
                    errors
                    version {
                        id
                        name
                        changelog
                        description
                    }
                }
            }
                """,
            {
                "input": {
                    "datasetId": str(dataset.id),
                    "name": "Version 1",
                    "changelog": "Version 1 changelog",
                }
            },
        )
        version = DatasetVersion.objects.get(
            id=r["data"]["createDatasetVersion"]["version"]["id"]
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "version": {
                    "id": str(version.id),
                    "name": "Version 1",
                    "changelog": "Version 1 changelog",
                    "description": "Version 1 changelog",
                },
            },
            r["data"]["createDatasetVersion"],
        )
        return version

    def test_create_duplicate(self):
        self.test_create_dataset_version()
        superuser = User.objects.get(email="superuser@blsq.com")
        dataset = Dataset.objects.get(name="Dataset")
        with self.assertRaises(IntegrityError):
            dataset.create_version(principal=superuser, name="Version 1")

    def test_create_dataset_version_with_files(self):
        superuser = self.create_user("superuser@blsq.com", is_superuser=True)
        workspace = self.create_workspace(superuser, "Workspace", "Description")
        dataset = self.create_dataset(
            superuser, workspace, "Dataset", "Dataset's description"
        )

        self.client.force_login(superuser)
        r = self.run_query(
            """
            mutation CreateDatasetVersion ($input: CreateDatasetVersionInput!) {
                createDatasetVersion(input: $input) {
                    success
                    errors
                    version {
                        id
                        name
                    }
                }
            }
            """,
            {
                "input": {
                    "datasetId": str(dataset.id),
                    "name": "Version with files",
                    "changelog": "Added data files",
                    "files": [
                        {
                            "uri": "data.csv",
                            "contentType": "text/csv",
                            "content": "a,b\n1,2\n3,4",
                        },
                        {
                            "uri": "meta.json",
                            "contentType": "application/json",
                            "content": '{"key": "value"}',
                        },
                    ],
                }
            },
        )
        result = r["data"]["createDatasetVersion"]
        self.assertTrue(result["success"])
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["version"]["name"], "Version with files")

        version = DatasetVersion.objects.get(id=result["version"]["id"])
        files = DatasetVersionFile.objects.filter(dataset_version=version)
        self.assertEqual(files.count(), 2)

        filenames = {f.filename for f in files}
        self.assertEqual(filenames, {"data.csv", "meta.json"})

        full_uri = version.get_full_uri("data.csv")
        blob = storage.get_bucket_object(settings.WORKSPACE_DATASETS_BUCKET, full_uri)
        self.assertIsNotNone(blob)

    def test_create_dataset_version_with_files_storage_failure(self):
        superuser = self.create_user("superuser@blsq.com", is_superuser=True)
        workspace = self.create_workspace(superuser, "Workspace", "Description")
        dataset = self.create_dataset(
            superuser, workspace, "Dataset", "Dataset's description"
        )

        original_save = storage.save_object
        call_count = 0

        def failing_save(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count > 1:
                raise Exception("Storage failure")
            return original_save(*args, **kwargs)

        self.client.force_login(superuser)
        with patch.object(storage, "save_object", side_effect=failing_save):
            r = self.run_query(
                """
                mutation CreateDatasetVersion ($input: CreateDatasetVersionInput!) {
                    createDatasetVersion(input: $input) {
                        success
                        errors
                    }
                }
                """,
                {
                    "input": {
                        "datasetId": str(dataset.id),
                        "name": "Should not exist",
                        "files": [
                            {
                                "uri": "ok.csv",
                                "contentType": "text/csv",
                                "content": "a,b",
                            },
                            {
                                "uri": "fail.csv",
                                "contentType": "text/csv",
                                "content": "c,d",
                            },
                        ],
                    }
                },
            )

        result = r["data"]["createDatasetVersion"]
        self.assertFalse(result["success"])
        self.assertIn("FILE_UPLOAD_FAILED", result["errors"])
        self.assertFalse(
            DatasetVersion.objects.filter(
                dataset=dataset, name="Should not exist"
            ).exists()
        )
        self.assertEqual(
            DatasetVersionFile.objects.filter(
                dataset_version__dataset=dataset,
                dataset_version__name="Should not exist",
            ).count(),
            0,
        )

    def test_generate_upload_url(self):
        superuser = self.create_user("superuser@blsq.com", is_superuser=True)
        workspace = self.create_workspace(
            superuser,
            name="My Workspace",
            description="Test workspace",
        )
        dataset = self.create_dataset(
            superuser, workspace, "Dataset", "Dataset description"
        )
        dataset_version = self.create_dataset_version(superuser, dataset=dataset)
        self.client.force_login(superuser)
        r = self.run_query(
            """
            mutation generateDatasetUploadUrl ($input: GenerateDatasetUploadUrlInput!) {
                generateDatasetUploadUrl(input: $input) {
                    uploadUrl
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "versionId": str(dataset_version.id),
                    "uri": "uri_file.csv",
                    "contentType": "text/csv",
                }
            },
        )
        self.assertEqual(
            r["data"]["generateDatasetUploadUrl"],
            {
                "uploadUrl": f"http://mockstorage.com/{settings.WORKSPACE_DATASETS_BUCKET}/{str(dataset.id)}/{str(dataset_version.id)}/uri_file.csv/upload",
                "success": True,
                "errors": [],
            },
        )

    def generate_upload_url(self, dataset_version, headers=None):
        return self.run_query(
            """
            mutation generateDatasetUploadUrl ($input: GenerateDatasetUploadUrlInput!) {
                generateDatasetUploadUrl(input: $input) {
                    uploadUrl
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "versionId": str(dataset_version.id),
                    "uri": "uri_file.csv",
                    "contentType": "text/csv",
                }
            },
            headers=headers or {},
        )["data"]["generateDatasetUploadUrl"]

    def create_running_pipeline_run(self, user, workspace):
        pipeline = Pipeline.objects.create(
            code=f"pipeline-{workspace.slug}", name="Pipeline", workspace=workspace
        )
        pipeline_version = PipelineVersion.objects.create(
            pipeline=pipeline, version_number=1, zipfile=b"zip"
        )
        run = pipeline.run(user, pipeline_version, PipelineRunTrigger.MANUAL, {})
        run.state = PipelineRunState.RUNNING
        run.save()
        return run

    def test_generate_upload_url_requires_write_permission(self):
        superuser = self.create_user("superuser@blsq.com", is_superuser=True)
        viewer = self.create_user("viewer@blsq.com")
        workspace = self.create_workspace(
            superuser,
            name="My Workspace",
            description="Test workspace",
        )
        self.join_workspace(viewer, workspace, WorkspaceMembershipRole.VIEWER)
        dataset = self.create_dataset(
            superuser, workspace, "Dataset", "Dataset description"
        )
        dataset_version = self.create_dataset_version(superuser, dataset=dataset)
        self.client.force_login(viewer)

        self.assertEqual(
            self.generate_upload_url(dataset_version),
            {"uploadUrl": None, "success": False, "errors": ["PERMISSION_DENIED"]},
        )

    def test_generate_upload_url_as_pipeline_run(self):
        """Pipelines upload dataset files through the SDK; only for their own workspace."""
        superuser = self.create_user("superuser@blsq.com", is_superuser=True)
        workspace = self.create_workspace(
            superuser, name="My Workspace", description="Test workspace"
        )
        other_workspace = self.create_workspace(
            superuser, name="Other Workspace", description="Test workspace"
        )
        dataset = self.create_dataset(
            superuser, workspace, "Dataset", "Dataset description"
        )
        dataset_version = self.create_dataset_version(superuser, dataset=dataset)

        for run_workspace, expected_success in [
            (workspace, True),
            (other_workspace, False),
        ]:
            with self.subTest(workspace=run_workspace.slug):
                run = self.create_running_pipeline_run(superuser, run_workspace)
                token = Signer().sign_object(str(run.access_token))
                result = self.generate_upload_url(
                    dataset_version, headers={"HTTP_Authorization": f"Bearer {token}"}
                )
                self.assertEqual(result["success"], expected_success, result)

    def test_get_file_by_name_returns_null_for_invalid_name(self):
        self.test_create_dataset_version()
        superuser = User.objects.get(email="superuser@blsq.com")
        dataset = Dataset.objects.get(name="Dataset")
        self.client.force_login(superuser)

        r = self.run_query(
            """
            query getFileByName($versionId: ID!, $name: String!) {
                datasetVersion(id: $versionId) {
                    fileByName(name: $name) {
                        filename
                    }
                }
            }
        """,
            {"versionId": str(dataset.latest_version.id), "name": "../x.csv"},
        )

        self.assertNotIn("errors", r)
        self.assertEqual({"datasetVersion": {"fileByName": None}}, r["data"])

    def test_get_file_by_name(self):
        self.test_create_dataset_version()
        superuser = User.objects.get(email="superuser@blsq.com")
        dataset = Dataset.objects.get(name="Dataset")
        self.client.force_login(superuser)

        r = self.run_query(
            """
            query getFileByName($versionId: ID!, $name: String!) {
                datasetVersion(id: $versionId) {
                    fileByName(name: $name) {
                        filename
                    }
                }
            }
        """,
            {"versionId": str(dataset.latest_version.id), "name": "file.csv"},
        )

        self.assertEqual({"datasetVersion": {"fileByName": None}}, r["data"])

        file = DatasetVersionFile.objects.create(
            dataset_version=dataset.latest_version,
            uri=dataset.latest_version.get_full_uri("file.csv"),
            created_by=superuser,
        )

        r = self.run_query(
            """
            query getFileByName($versionId: ID!, $name: String!) {
                datasetVersion(id: $versionId) {
                    fileByName(name: $name) {
                        filename
                    }
                }
            }
        """,
            {"versionId": str(dataset.latest_version.id), "name": "file.csv"},
        )

        self.assertEqual(
            {"datasetVersion": {"fileByName": {"filename": file.filename}}}, r["data"]
        )

    def test_get_file_metadata(self):
        self.test_create_dataset_version()
        superuser = User.objects.get(email="superuser@blsq.com")
        dataset = Dataset.objects.get(name="Dataset")
        self.client.force_login(superuser)
        file = DatasetVersionFile.objects.create(
            dataset_version=dataset.latest_version,
            uri=dataset.latest_version.get_full_uri("file.csv"),
            created_by=superuser,
        )
        sample = DatasetFileSample.objects.create(
            dataset_version_file=file,
            sample=json.dumps({"key": "value"}),
            status=DatasetFileSample.STATUS_PROCESSING,
        )
        metadataAttribute = MetadataAttribute.objects.create(
            key="key1",
            value="value1",
            system=True,
            object_content_type_id=ContentType.objects.get_for_model(
                DatasetVersionFile
            ).id,
            object_id=file.id,
        )
        r = self.run_query(
            """
                    query GetDatasetVersionFile($id: ID!) {
                      datasetVersionFile(id: $id) {
                        filename
                         attributes {
                                        key, value, system
                                        }
                        fileSample {
                          status
                          sample
                        }
                      }
                    }
        """,
            {"id": str(file.id)},
        )
        self.assertEqual(
            {
                "datasetVersionFile": {
                    "filename": file.filename,
                    "attributes": [
                        {
                            "key": metadataAttribute.key,
                            "value": metadataAttribute.value,
                            "system": metadataAttribute.system,
                        }
                    ],
                    "fileSample": {"status": sample.status, "sample": sample.sample},
                }
            },
            r["data"],
        )

    def test_get_file_sample_no_row_unsupported_file(self):
        self.test_create_dataset_version()
        superuser = User.objects.get(email="superuser@blsq.com")
        dataset = Dataset.objects.get(name="Dataset")
        self.client.force_login(superuser)
        file = DatasetVersionFile.objects.create(
            dataset_version=dataset.latest_version,
            uri=dataset.latest_version.get_full_uri("report.txt"),
            created_by=superuser,
        )
        with self.assertNoLogs("root", level="WARNING"):
            r = self.run_query(
                """
                        query GetDatasetVersionFile($id: ID!) {
                          datasetVersionFile(id: $id) {
                            filename
                            fileSample {
                              status
                            }
                          }
                        }
            """,
                {"id": str(file.id)},
            )
        self.assertEqual(
            {
                "datasetVersionFile": {
                    "filename": file.filename,
                    "fileSample": None,
                }
            },
            r["data"],
        )

    def test_get_file_sample_no_row_supported_file_warns(self):
        self.test_create_dataset_version()
        superuser = User.objects.get(email="superuser@blsq.com")
        dataset = Dataset.objects.get(name="Dataset")
        self.client.force_login(superuser)
        file = DatasetVersionFile.objects.create(
            dataset_version=dataset.latest_version,
            uri=dataset.latest_version.get_full_uri("file.csv"),
            created_by=superuser,
        )
        with self.assertLogs(level="WARNING") as captured:
            r = self.run_query(
                """
                        query GetDatasetVersionFile($id: ID!) {
                          datasetVersionFile(id: $id) {
                            filename
                            fileSample {
                              status
                            }
                          }
                        }
            """,
                {"id": str(file.id)},
            )
        self.assertEqual(
            {
                "datasetVersionFile": {
                    "filename": file.filename,
                    "fileSample": None,
                }
            },
            r["data"],
        )
        self.assertTrue(
            any(
                "No sample found for supported file file.csv" in message
                for message in captured.output
            ),
            captured.output,
        )

    def test_get_file_metadata_fail(self):
        self.test_create_dataset_version()
        superuser = User.objects.get(email="superuser@blsq.com")
        dataset = Dataset.objects.get(name="Dataset")
        self.client.force_login(superuser)
        file = DatasetVersionFile.objects.create(
            dataset_version=dataset.latest_version,
            uri=dataset.latest_version.get_full_uri("file.csv"),
            created_by=superuser,
        )
        sample = DatasetFileSample.objects.create(
            dataset_version_file=file,
            sample=json.dumps({}),
            status=DatasetFileSample.STATUS_FAILED,
            status_reason="ParserError: Error tokenizing data",
        )
        r = self.run_query(
            """
                    query GetDatasetVersionFile($id: ID!) {
                      datasetVersionFile(id: $id) {
                        filename
                        fileSample {
                          status
                          statusReason
                        }
                      }
                    }
        """,
            {"id": str(file.id)},
        )
        self.assertEqual(
            {
                "datasetVersionFile": {
                    "filename": file.filename,
                    "fileSample": {
                        "status": sample.status,
                        "statusReason": sample.status_reason,
                    },
                }
            },
            r["data"],
        )

    COLUMN_HASHES = {
        "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa": "country",
        "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb": "cases",
    }
    COLUMNS_AND_SAMPLE_QUERY = """
        query GetDatasetVersionFile($id: ID!) {
          datasetVersionFile(id: $id) {
            columns
            fileSample {
              sample
            }
          }
        }
    """

    def create_profiled_file(self, sample, properties=None):
        self.test_create_dataset_version()
        superuser = User.objects.get(email="superuser@blsq.com")
        dataset = Dataset.objects.get(name="Dataset")
        self.client.force_login(superuser)
        file = DatasetVersionFile.objects.create(
            dataset_version=dataset.latest_version,
            uri=dataset.latest_version.get_full_uri("file.csv"),
            created_by=superuser,
            properties=properties or {},
        )
        DatasetFileSample.objects.create(
            dataset_version_file=file,
            sample=sample,
            status=DatasetFileSample.STATUS_FINISHED,
        )
        return file

    def test_get_file_columns_and_ordered_sample(self):
        file = self.create_profiled_file(
            # keys stored in jsonb order, not file order, plus an unprofiled column
            sample=[{"cases": 0, "country": "c0", "notes": "n0"}],
            properties={
                "columns": self.COLUMN_HASHES,
                "column_order": list(self.COLUMN_HASHES),
            },
        )
        r = self.run_query(self.COLUMNS_AND_SAMPLE_QUERY, {"id": str(file.id)})
        data = r["data"]["datasetVersionFile"]
        self.assertEqual(data["columns"], ["country", "cases"])
        self.assertEqual(
            list(data["fileSample"]["sample"][0]), ["country", "cases", "notes"]
        )

    def test_get_file_columns_falls_back_to_columns_map(self):
        file = self.create_profiled_file(
            sample=[], properties={"columns": self.COLUMN_HASHES}
        )
        r = self.run_query(self.COLUMNS_AND_SAMPLE_QUERY, {"id": str(file.id)})
        data = r["data"]["datasetVersionFile"]
        self.assertEqual(data["columns"], ["country", "cases"])
        self.assertEqual(data["fileSample"]["sample"], [])

    def test_get_file_columns_without_properties(self):
        file = self.create_profiled_file(sample=[{"cases": 0, "country": "c0"}])
        r = self.run_query(self.COLUMNS_AND_SAMPLE_QUERY, {"id": str(file.id)})
        data = r["data"]["datasetVersionFile"]
        self.assertIsNone(data["columns"])
        self.assertEqual(data["fileSample"]["sample"], [{"cases": 0, "country": "c0"}])

    def test_prepare_version_file_download(self):
        serena = self.create_user("sereba@blsq.org", is_superuser=True)
        workspace = self.create_workspace(
            serena,
            name="My Workspace",
            description="Test workspace",
        )

        olivia = self.create_user(
            "olivia@blsq.org",
        )
        self.join_workspace(
            olivia, workspace=workspace, role=WorkspaceMembershipRole.ADMIN
        )

        robert = self.create_user(
            "robert@blsq.org",
        )
        self.join_workspace(
            robert, workspace=workspace, role=WorkspaceMembershipRole.VIEWER
        )

        dataset = self.create_dataset(
            olivia, workspace, "Dataset", "Dataset description"
        )
        dataset_version = self.create_dataset_version(olivia, dataset=dataset)
        version_file = self.create_dataset_version_file(
            olivia, dataset_version=dataset_version
        )
        storage.save_object(
            settings.WORKSPACE_DATASETS_BUCKET,
            version_file.uri,
            BytesIO(b"some content"),
        )

        for user in [robert, olivia]:
            self.client.force_login(user)
            r = self.run_query(
                """
                mutation PrepareVersionFileDownload ($input: PrepareVersionFileDownloadInput!) {
                    prepareVersionFileDownload(input: $input) {
                        downloadUrl
                        success
                        errors
                    }
                }
                """,
                {
                    "input": {
                        "fileId": str(version_file.id),
                    }
                },
            )
            self.assertEqual(
                {
                    "success": True,
                    "errors": [],
                    "downloadUrl": f"http://mockstorage.com/{settings.WORKSPACE_DATASETS_BUCKET}/{version_file.uri}",
                },
                r["data"]["prepareVersionFileDownload"],
            )

    def test_prepare_version_file_download_linked_dataset(self):
        serena = self.create_user("sereba@blsq.org", is_superuser=True)
        src_workspace = self.create_workspace(
            serena,
            name="Source Workspace",
            description="Test workspace",
        )

        dataset = self.create_dataset(
            serena, src_workspace, "Dataset", "Dataset description"
        )
        dataset_version = self.create_dataset_version(serena, dataset=dataset)
        version_file = self.create_dataset_version_file(
            serena, dataset_version=dataset_version
        )
        storage.save_object(
            settings.WORKSPACE_DATASETS_BUCKET,
            version_file.uri,
            BytesIO(b"some content"),
        )

        tgt_workspace = self.create_workspace(
            serena, "Target Workspace", "Test workspace"
        )
        olivia = self.create_user(
            "olivia@blsq.org",
        )
        self.join_workspace(
            olivia, workspace=tgt_workspace, role=WorkspaceMembershipRole.ADMIN
        )

        self.client.force_login(olivia)
        r = self.run_query(
            """
            mutation PrepareVersionFileDownload ($input: PrepareVersionFileDownloadInput!) {
                prepareVersionFileDownload(input: $input) {
                    downloadUrl
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "fileId": str(version_file.id),
                }
            },
        )

        self.assertEqual(
            {
                "success": False,
                "errors": ["FILE_NOT_FOUND"],
                "downloadUrl": None,
            },
            r["data"]["prepareVersionFileDownload"],
        )
        dataset.link(principal=olivia, workspace=tgt_workspace)

        r = self.run_query(
            """
            mutation PrepareVersionFileDownload ($input: PrepareVersionFileDownloadInput!) {
                prepareVersionFileDownload(input: $input) {
                    downloadUrl
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "fileId": str(version_file.id),
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "downloadUrl": f"http://mockstorage.com/{settings.WORKSPACE_DATASETS_BUCKET}/{version_file.uri}",
            },
            r["data"]["prepareVersionFileDownload"],
        )

    def test_update_dataset_version(self):
        version = self.test_create_dataset_version()
        self.client.force_login(version.created_by)
        r = self.run_query(
            """
            mutation UpdateDatasetVersion ($input: UpdateDatasetVersionInput!) {
                updateDatasetVersion(input: $input) {
                    version {
                        name
                        changelog
                    }
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "versionId": str(version.id),
                    "name": "New name",
                    "changelog": "New changelog",
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "version": {"name": "New name", "changelog": "New changelog"},
            },
            r["data"]["updateDatasetVersion"],
        )

    def test_delete_dataset_version(self):
        superuser = self.create_user("superuser@blsq.com", is_superuser=True)
        user = self.create_user("user@blsq.com")
        workspace = self.create_workspace(superuser, "My Workspace", "Test workspace")
        membership = self.join_workspace(
            user, workspace, WorkspaceMembershipRole.VIEWER
        )

        dataset = self.create_dataset(
            superuser, workspace, "My dataset", "Description of dataset"
        )
        version = self.create_dataset_version(superuser, dataset=dataset, name="v1")

        self.client.force_login(user)
        r = self.run_query(
            """
            mutation DeleteDatasetVersion ($input: DeleteDatasetVersionInput!) {
                deleteDatasetVersion(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "versionId": str(version.id),
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"]},
            r["data"]["deleteDatasetVersion"],
        )

        membership.role = WorkspaceMembershipRole.EDITOR
        membership.save()
        r = self.run_query(
            """
            mutation DeleteDatasetVersion ($input: DeleteDatasetVersionInput!) {
                deleteDatasetVersion(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "versionId": str(version.id),
                }
            },
        )
        self.assertEqual(
            {"success": True, "errors": []},
            r["data"]["deleteDatasetVersion"],
        )
        self.assertFalse(DatasetVersion.objects.filter(id=version.id).exists())

    def test_delete_dataset_version_not_found(self):
        superuser = self.create_user("superuser@blsq.com", is_superuser=True)
        workspace = self.create_workspace(superuser, "My Workspace", "Test workspace")
        self.create_dataset(superuser, workspace, "My dataset", "Description")

        self.client.force_login(superuser)
        r = self.run_query(
            """
            mutation DeleteDatasetVersion ($input: DeleteDatasetVersionInput!) {
                deleteDatasetVersion(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "versionId": "00000000-0000-0000-0000-000000000000",
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["VERSION_NOT_FOUND"]},
            r["data"]["deleteDatasetVersion"],
        )


class DatasetOrganizationSharingGraphQLTest(GraphQLTestCase, DatasetTestMixin):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

        cls.organization = Organization.objects.create(
            name="Test Organization",
            short_name="test-org-gql",
            organization_type="CORPORATE",
        )

        cls.org_admin = User.objects.create_user(
            "org_admin@bluesquarehub.com", "password"
        )
        cls.org_member = User.objects.create_user(
            "org_member@bluesquarehub.com", "password"
        )
        cls.org_member_from_different_workspace = User.objects.create_user(
            "org_member_from_different_workspace@bluesquarehub.com", "password"
        )
        cls.non_member = User.objects.create_user(
            "non_member@bluesquarehub.com", "password"
        )

        OrganizationMembership.objects.get_or_create(
            organization=cls.organization,
            user=cls.org_admin,
            defaults={"role": OrganizationMembershipRole.ADMIN},
        )

        cls.workspace = create_workspace(
            principal=cls.org_admin,
            name="Test Workspace",
            description="Test workspace",
            organization=cls.organization,
        )
        cls.workspace2 = create_workspace(
            principal=cls.org_admin,
            name="Test Workspace2",
            description="Test workspace2",
            organization=cls.organization,
        )
        OrganizationMembership.objects.get_or_create(
            organization=cls.organization,
            user=cls.org_member,
            defaults={"role": OrganizationMembershipRole.MEMBER},
        )
        OrganizationMembership.objects.get_or_create(
            organization=cls.organization,
            user=cls.org_member_from_different_workspace,
            defaults={"role": OrganizationMembershipRole.MEMBER},
        )

        cls.dataset = Dataset.objects.create_if_has_perm(
            cls.org_admin,
            cls.workspace,
            name="Test Dataset",
            description="Test dataset for organization sharing",
        )

        WorkspaceMembership.objects.get_or_create(
            workspace=cls.workspace,
            user=cls.org_member,
            defaults={"role": WorkspaceMembershipRole.VIEWER},
        )
        WorkspaceMembership.objects.get_or_create(
            workspace=cls.workspace2,
            user=cls.org_member_from_different_workspace,
            defaults={"role": WorkspaceMembershipRole.VIEWER},
        )

    def test_update_dataset_with_organization_sharing_by_org_admin(self):
        self.client.force_login(self.org_admin)

        self.assertFalse(self.dataset.shared_with_organization)

        r = self.run_query(
            """
            mutation UpdateDataset ($input: UpdateDatasetInput!) {
                updateDataset(input: $input) {
                    dataset {
                        id
                        name
                        sharedWithOrganization
                    }
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "datasetId": str(self.dataset.id),
                    "sharedWithOrganization": True,
                }
            },
        )

        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "dataset": {
                    "id": str(self.dataset.id),
                    "name": "Test Dataset",
                    "sharedWithOrganization": True,
                },
            },
            r["data"]["updateDataset"],
        )

        self.dataset.refresh_from_db()
        self.assertTrue(self.dataset.shared_with_organization)

    def test_update_dataset_with_organization_sharing_by_non_member(self):
        self.client.force_login(self.non_member)

        r = self.run_query(
            """
            mutation UpdateDataset ($input: UpdateDatasetInput!) {
                updateDataset(input: $input) {
                    dataset {
                        id
                    }
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "datasetId": str(self.dataset.id),
                    "sharedWithOrganization": True,
                }
            },
        )

        self.assertEqual(
            {
                "success": False,
                "errors": ["DATASET_NOT_FOUND"],
                "dataset": None,
            },
            r["data"]["updateDataset"],
        )

    def test_share_dataset_publicly_with_chosen_slug(self):
        self.client.force_login(self.org_admin)
        mutation = """
            mutation UpdateDataset ($input: UpdateDatasetInput!) {
                updateDataset(input: $input) {
                    dataset {
                        visibility
                        publicSlug
                        sharedWithOrganization
                        permissions { share }
                    }
                    success
                    errors
                }
            }
        """

        r = self.run_query(
            mutation,
            {
                "input": {
                    "datasetId": str(self.dataset.id),
                    "visibility": "PUBLIC",
                    "publicSlug": "test-public-dataset",
                }
            },
        )
        self.assertEqual(
            {
                "success": True,
                "errors": [],
                "dataset": {
                    "visibility": "PUBLIC",
                    "publicSlug": "test-public-dataset",
                    "sharedWithOrganization": True,
                    "permissions": {"share": True},
                },
            },
            r["data"]["updateDataset"],
        )

        r = self.run_query(
            mutation,
            {"input": {"datasetId": str(self.dataset.id), "publicSlug": "renamed"}},
        )
        self.assertEqual(
            {"success": False, "errors": ["PUBLIC_SLUG_LOCKED"], "dataset": None},
            r["data"]["updateDataset"],
        )

    @patch("hexa.datasets.schema.mutations.track")
    def test_update_dataset_visibility_tracks_event(self, mock_track):
        self.client.force_login(self.org_admin)
        mutation = """
            mutation UpdateDataset ($input: UpdateDatasetInput!) {
                updateDataset(input: $input) {
                    success
                    errors
                }
            }
        """

        r = self.run_query(
            mutation,
            {
                "input": {
                    "datasetId": str(self.dataset.id),
                    "visibility": "ORGANIZATION",
                }
            },
        )
        self.assertEqual({"success": True, "errors": []}, r["data"]["updateDataset"])
        mock_track.assert_called_once_with(
            ANY,
            "datasets.dataset_visibility_changed",
            {
                "dataset_id": self.dataset.slug,
                "workspace": self.workspace.slug,
                "previous_visibility": DatasetVisibility.WORKSPACE,
                "visibility": DatasetVisibility.ORGANIZATION,
            },
        )

        # Echoing the same visibility should not emit a duplicate event
        mock_track.reset_mock()
        r = self.run_query(
            mutation,
            {
                "input": {
                    "datasetId": str(self.dataset.id),
                    "visibility": "ORGANIZATION",
                }
            },
        )
        self.assertEqual({"success": True, "errors": []}, r["data"]["updateDataset"])
        mock_track.assert_not_called()

        r = self.run_query(
            mutation,
            {
                "input": {
                    "datasetId": str(self.dataset.id),
                    "visibility": "PUBLIC",
                }
            },
        )
        self.assertEqual({"success": True, "errors": []}, r["data"]["updateDataset"])
        mock_track.assert_called_once_with(
            ANY,
            "datasets.dataset_visibility_changed",
            {
                "dataset_id": self.dataset.slug,
                "workspace": self.workspace.slug,
                "previous_visibility": DatasetVisibility.ORGANIZATION,
                "visibility": DatasetVisibility.PUBLIC,
            },
        )

    @patch("hexa.datasets.schema.mutations.track")
    def test_update_dataset_shared_with_organization_tracks_visibility_change(
        self, mock_track
    ):
        self.client.force_login(self.org_admin)
        mutation = """
            mutation UpdateDataset ($input: UpdateDatasetInput!) {
                updateDataset(input: $input) {
                    success
                    errors
                }
            }
        """

        r = self.run_query(
            mutation,
            {
                "input": {
                    "datasetId": str(self.dataset.id),
                    "sharedWithOrganization": True,
                }
            },
        )
        self.assertEqual({"success": True, "errors": []}, r["data"]["updateDataset"])
        mock_track.assert_called_once_with(
            ANY,
            "datasets.dataset_visibility_changed",
            {
                "dataset_id": self.dataset.slug,
                "workspace": self.workspace.slug,
                "previous_visibility": DatasetVisibility.WORKSPACE,
                "visibility": DatasetVisibility.ORGANIZATION,
            },
        )

        mock_track.reset_mock()
        r = self.run_query(
            mutation,
            {
                "input": {
                    "datasetId": str(self.dataset.id),
                    "sharedWithOrganization": False,
                }
            },
        )
        self.assertEqual({"success": True, "errors": []}, r["data"]["updateDataset"])
        mock_track.assert_called_once_with(
            ANY,
            "datasets.dataset_visibility_changed",
            {
                "dataset_id": self.dataset.slug,
                "workspace": self.workspace.slug,
                "previous_visibility": DatasetVisibility.ORGANIZATION,
                "visibility": DatasetVisibility.WORKSPACE,
            },
        )

    @patch("hexa.datasets.schema.mutations.track")
    def test_update_dataset_name_without_visibility_change_does_not_track(
        self, mock_track
    ):
        self.client.force_login(self.org_admin)
        r = self.run_query(
            """
            mutation UpdateDataset ($input: UpdateDatasetInput!) {
                updateDataset(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "datasetId": str(self.dataset.id),
                    "name": "Renamed Dataset",
                }
            },
        )
        self.assertEqual({"success": True, "errors": []}, r["data"]["updateDataset"])
        mock_track.assert_not_called()

    @patch("hexa.datasets.schema.mutations.track")
    def test_update_dataset_permission_denied_does_not_track(self, mock_track):
        self.client.force_login(self.org_member)
        r = self.run_query(
            """
            mutation UpdateDataset ($input: UpdateDatasetInput!) {
                updateDataset(input: $input) {
                    success
                    errors
                }
            }
            """,
            {
                "input": {
                    "datasetId": str(self.dataset.id),
                    "visibility": "ORGANIZATION",
                }
            },
        )
        self.assertEqual(
            {"success": False, "errors": ["PERMISSION_DENIED"]},
            r["data"]["updateDataset"],
        )
        mock_track.assert_not_called()

    def test_query_dataset_shared_with_organization_field(self):
        self.client.force_login(self.org_admin)

        self.dataset.visibility = DatasetVisibility.ORGANIZATION
        self.dataset.save()

        r = self.run_query(
            """
            query GetDataset($id: ID!) {
                dataset(id: $id) {
                    id
                    name
                    sharedWithOrganization
                }
            }
            """,
            {"id": str(self.dataset.id)},
        )

        self.assertEqual(
            {
                "id": str(self.dataset.id),
                "name": "Test Dataset",
                "sharedWithOrganization": True,
            },
            r["data"]["dataset"],
        )

    def test_organization_member_can_access_shared_dataset_via_graphql(self):
        self.dataset.visibility = DatasetVisibility.ORGANIZATION
        self.dataset.save()

        self.client.force_login(self.org_member_from_different_workspace)

        r = self.run_query(
            """
            query GetDataset($id: ID!) {
                dataset(id: $id) {
                    id
                    name
                    sharedWithOrganization
                }
            }
            """,
            {"id": str(self.dataset.id)},
        )

        self.assertEqual(
            {
                "id": str(self.dataset.id),
                "name": "Test Dataset",
                "sharedWithOrganization": True,
            },
            r["data"]["dataset"],
        )


class DatasetLinkBySlugTest(GraphQLTestCase, DatasetTestMixin):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

        cls.organization = Organization.objects.create(
            name="Test Org",
            short_name="test-org",
            organization_type="CORPORATE",
        )
        cls.unrelated_organization = Organization.objects.create(
            name="Test Unrelated Org",
            short_name="test-unrelated-org",
            organization_type="CORPORATE",
        )

        cls.org_admin = User.objects.create_user("admin@test.org", "password")
        cls.org_member = User.objects.create_user("member@test.org", "password")
        cls.external_user = User.objects.create_user("external@test.org", "password")

        OrganizationMembership.objects.create(
            organization=cls.organization,
            user=cls.org_admin,
            role=OrganizationMembershipRole.ADMIN,
        )
        OrganizationMembership.objects.create(
            organization=cls.organization,
            user=cls.org_member,
            role=OrganizationMembershipRole.MEMBER,
        )
        OrganizationMembership.objects.create(
            organization=cls.unrelated_organization,
            user=cls.org_member,
            role=OrganizationMembershipRole.MEMBER,
        )

        cls.source_workspace = create_workspace(
            principal=cls.org_admin,
            name="Source Workspace",
            description="Source workspace",
            organization=cls.organization,
        )

        cls.target_workspace = create_workspace(
            principal=cls.org_admin,
            name="Target Workspace",
            description="Target workspace",
            organization=cls.organization,
        )

        WorkspaceMembership.objects.create(
            workspace=cls.target_workspace,
            user=cls.org_member,
            role=WorkspaceMembershipRole.VIEWER,
        )

        cls.dataset = Dataset.objects.create_if_has_perm(
            cls.org_admin,
            cls.source_workspace,
            name="Test Dataset",
            description="Test dataset",
        )

    def test_dataset_link_by_slug_direct_workspace_access(self):
        WorkspaceMembership.objects.create(
            workspace=self.source_workspace,
            user=self.org_member,
            role=WorkspaceMembershipRole.VIEWER,
        )

        self.client.force_login(self.org_member)
        r = self.run_query(
            """
            query DatasetLinkBySlug($datasetSlug: String!, $workspaceSlug: String!) {
                datasetLinkBySlug(datasetSlug: $datasetSlug, workspaceSlug: $workspaceSlug) {
                    id
                    dataset {
                        name
                        slug
                    }
                    workspace {
                        slug
                    }
                }
            }
            """,
            {
                "datasetSlug": self.dataset.slug,
                "workspaceSlug": self.source_workspace.slug,
            },
        )

        dataset_link = DatasetLink.objects.get(
            dataset=self.dataset, workspace=self.source_workspace
        )

        self.assertEqual(
            {
                "datasetLinkBySlug": {
                    "id": str(dataset_link.id),
                    "dataset": {
                        "name": "Test Dataset",
                        "slug": self.dataset.slug,
                    },
                    "workspace": {
                        "slug": self.source_workspace.slug,
                    },
                }
            },
            r["data"],
        )

    def test_dataset_link_by_slug_shared_to_workspace(self):
        self.dataset.link(principal=self.org_admin, workspace=self.target_workspace)

        self.client.force_login(self.org_member)
        r = self.run_query(
            """
            query DatasetLinkBySlug($datasetSlug: String!, $workspaceSlug: String!) {
                datasetLinkBySlug(datasetSlug: $datasetSlug, workspaceSlug: $workspaceSlug) {
                    id
                    dataset {
                        name
                        slug
                    }
                    workspace {
                        slug
                    }
                }
            }
            """,
            {
                "datasetSlug": self.dataset.slug,
                "workspaceSlug": self.target_workspace.slug,
            },
        )

        dataset_link = DatasetLink.objects.get(
            dataset=self.dataset, workspace=self.target_workspace
        )

        self.assertEqual(
            {
                "datasetLinkBySlug": {
                    "id": str(dataset_link.id),
                    "dataset": {
                        "name": "Test Dataset",
                        "slug": self.dataset.slug,
                    },
                    "workspace": {
                        "slug": self.target_workspace.slug,
                    },
                }
            },
            r["data"],
        )

    def test_dataset_link_by_slug_organization_shared(self):
        self.dataset.visibility = DatasetVisibility.ORGANIZATION
        self.dataset.save()

        self.client.force_login(self.org_member)
        r = self.run_query(
            """
            query DatasetLinkBySlug($datasetSlug: String!, $workspaceSlug: String!) {
                datasetLinkBySlug(datasetSlug: $datasetSlug, workspaceSlug: $workspaceSlug) {
                    id
                    dataset {
                        name
                        slug
                        sharedWithOrganization
                    }
                }
            }
            """,
            {
                "datasetSlug": self.dataset.slug,
                "workspaceSlug": self.target_workspace.slug,
            },
        )

        dataset_link = DatasetLink.objects.get(
            dataset=self.dataset, workspace=self.source_workspace
        )

        self.assertEqual(
            {
                "datasetLinkBySlug": {
                    "id": str(dataset_link.id),
                    "dataset": {
                        "name": "Test Dataset",
                        "slug": self.dataset.slug,
                        "sharedWithOrganization": True,
                    },
                }
            },
            r["data"],
        )

    def test_dataset_link_by_slug_unrelated_organization_not_shared(self):
        self.dataset.visibility = DatasetVisibility.ORGANIZATION
        self.dataset.workspace.organization = self.unrelated_organization

        self.dataset.workspace.save()
        self.dataset.save()

        self.client.force_login(self.org_member)
        r = self.run_query(
            """
            query DatasetLinkBySlug($datasetSlug: String!, $workspaceSlug: String!) {
                datasetLinkBySlug(datasetSlug: $datasetSlug, workspaceSlug: $workspaceSlug) {
                    id
                    dataset {
                        name
                        slug
                        sharedWithOrganization
                    }
                }
            }
            """,
            {
                "datasetSlug": self.dataset.slug,
                "workspaceSlug": self.target_workspace.slug,
            },
        )

        self.assertEqual({"datasetLinkBySlug": None}, r["data"])

    def test_dataset_link_by_slug_not_found(self):
        self.client.force_login(self.external_user)
        r = self.run_query(
            """
            query DatasetLinkBySlug($datasetSlug: String!, $workspaceSlug: String!) {
                datasetLinkBySlug(datasetSlug: $datasetSlug, workspaceSlug: $workspaceSlug) {
                    id
                }
            }
            """,
            {
                "datasetSlug": self.dataset.slug,
                "workspaceSlug": self.source_workspace.slug,
            },
        )

        self.assertEqual({"datasetLinkBySlug": None}, r["data"])

    def test_dataset_link_by_slug_priority_order(self):
        WorkspaceMembership.objects.create(
            workspace=self.source_workspace,
            user=self.org_member,
            role=WorkspaceMembershipRole.VIEWER,
        )

        self.dataset.link(principal=self.org_admin, workspace=self.target_workspace)

        self.dataset.visibility = DatasetVisibility.ORGANIZATION
        self.dataset.save()

        self.client.force_login(self.org_member)

        r = self.run_query(
            """
            query DatasetLinkBySlug($datasetSlug: String!, $workspaceSlug: String!) {
                datasetLinkBySlug(datasetSlug: $datasetSlug, workspaceSlug: $workspaceSlug) {
                    id
                    workspace {
                        slug
                    }
                }
            }
            """,
            {
                "datasetSlug": self.dataset.slug,
                "workspaceSlug": self.target_workspace.slug,
            },
        )

        target_link = DatasetLink.objects.get(
            dataset=self.dataset, workspace=self.target_workspace
        )

        self.assertEqual(
            {
                "datasetLinkBySlug": {
                    "id": str(target_link.id),
                    "workspace": {
                        "slug": self.target_workspace.slug,
                    },
                }
            },
            r["data"],
        )

    def test_dataset_link_by_slug_shared_workspace_without_source_access(self):
        """
        Test that a user in workspace test2 can access a dataset created in workspace test
        that was shared with test2, even though the user has no access to workspace test.
        """
        user_test = User.objects.create_user("test@test.org", "password")
        WorkspaceMembership.objects.create(
            workspace=self.source_workspace,
            user=user_test,
            role=WorkspaceMembershipRole.ADMIN,
        )

        dataset = Dataset.objects.create_if_has_perm(
            user_test,
            self.source_workspace,
            name="Shared Dataset",
            description="Dataset shared from test to test2",
        )

        dataset.link(principal=user_test, workspace=self.target_workspace)

        # Create admin_test2 who has access ONLY to target_workspace (test2)
        # and NOT to source_workspace (test)
        admin_test2 = User.objects.create_user("admin_test2@test.org", "password")
        WorkspaceMembership.objects.create(
            workspace=self.target_workspace,
            user=admin_test2,
            role=WorkspaceMembershipRole.ADMIN,
        )

        self.assertFalse(
            WorkspaceMembership.objects.filter(
                workspace=self.source_workspace, user=admin_test2
            ).exists()
        )

        self.client.force_login(admin_test2)
        r = self.run_query(
            """
            query DatasetLinkBySlug($datasetSlug: String!, $workspaceSlug: String!) {
                datasetLinkBySlug(datasetSlug: $datasetSlug, workspaceSlug: $workspaceSlug) {
                    id
                    dataset {
                        name
                        slug
                    }
                    workspace {
                        slug
                    }
                }
            }
            """,
            {
                "datasetSlug": dataset.slug,
                "workspaceSlug": self.source_workspace.slug,
            },
        )

        dataset_link = DatasetLink.objects.get(
            dataset=dataset, workspace=self.target_workspace
        )

        self.assertEqual(
            {
                "datasetLinkBySlug": {
                    "id": str(dataset_link.id),
                    "dataset": {
                        "name": "Shared Dataset",
                        "slug": dataset.slug,
                    },
                    "workspace": {
                        "slug": self.target_workspace.slug,
                    },
                }
            },
            r["data"],
        )


class PublicDatasetGraphQLTest(GraphQLTestCase, DatasetTestMixin):
    ANONYMOUS_ATTRIBUTE = {"key": "description", "createdBy": None, "updatedBy": None}
    PUBLIC_DATASET_QUERY = """
        query PublicDataset($slug: String!) {
            publicDataset(slug: $slug) {
                name
                workspaceName
                organizationName
                workspace { slug }
                createdBy { email }
                links { totalItems }
                attributes { key createdBy { email } updatedBy { email } }
                latestVersion {
                    createdBy { email }
                    files {
                        items {
                            filename
                            createdBy { email }
                            attributes { key createdBy { email } updatedBy { email } }
                            downloadUrl
                        }
                    }
                }
            }
        }
    """

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        storage.reset()
        storage.create_bucket(settings.WORKSPACE_DATASETS_BUCKET)
        organization = Organization.objects.create(
            name="Health Org", short_name="health-org", organization_type="CORPORATE"
        )
        cls.superuser = User.objects.create_user(
            "superuser@blsq.org", "password", is_superuser=True
        )
        cls.member = User.objects.create_user("member@blsq.org", "password")
        cls.outsider = User.objects.create_user("outsider@blsq.org", "password")
        cls.workspace = create_workspace(
            cls.superuser,
            name="Malaria Workspace",
            description="",
            organization=organization,
        )
        WorkspaceMembership.objects.create(
            workspace=cls.workspace,
            user=cls.member,
            role=WorkspaceMembershipRole.VIEWER,
        )
        cls.dataset = Dataset.objects.create_if_has_perm(
            cls.superuser, cls.workspace, name="Malaria", description="Cases"
        )
        version = cls.create_dataset_version(cls.superuser, dataset=cls.dataset)
        cls.file = cls.create_dataset_version_file(
            cls.superuser, dataset_version=version
        )
        for target in [cls.dataset, cls.file]:
            target.update_or_create_attribute(
                key="description", value="Cases", principal=cls.superuser
            )
        Dataset.objects.filter(pk=cls.dataset.pk).update(
            visibility=DatasetVisibility.PUBLIC, public_slug="malaria"
        )

    def setUp(self):
        storage.save_object(
            settings.WORKSPACE_DATASETS_BUCKET, self.file.uri, BytesIO(b"content")
        )

    def set_visibility(self, visibility):
        Dataset.objects.filter(pk=self.dataset.pk).update(visibility=visibility)

    def query_public_dataset(self, headers={}):
        return self.run_query(
            self.PUBLIC_DATASET_QUERY, {"slug": "malaria"}, headers=headers
        )["data"]["publicDataset"]

    def prepare_download(self):
        return self.run_query(
            """
            mutation PrepareVersionFileDownload($input: PrepareVersionFileDownloadInput!) {
                prepareVersionFileDownload(input: $input) { success errors }
            }
            """,
            {"input": {"fileId": str(self.file.id)}},
        )["data"]["prepareVersionFileDownload"]

    def test_visitor_reads_content_but_not_provenance(self):
        for user in [None, self.outsider]:
            with self.subTest(user=user):
                self.client.logout()
                if user:
                    self.client.force_login(user)
                dataset = self.query_public_dataset()

                self.assertEqual(dataset["name"], "Malaria")
                self.assertEqual(dataset["workspaceName"], "Malaria Workspace")
                self.assertEqual(dataset["organizationName"], "Health Org")
                self.assertIsNone(dataset["workspace"])
                self.assertIsNone(dataset["createdBy"])
                self.assertEqual(dataset["links"]["totalItems"], 0)
                self.assertEqual(dataset["attributes"], [self.ANONYMOUS_ATTRIBUTE])
                version = dataset["latestVersion"]
                self.assertIsNone(version["createdBy"])
                [file] = version["files"]["items"]
                self.assertIsNone(file["createdBy"])
                self.assertEqual(file["attributes"], [self.ANONYMOUS_ATTRIBUTE])
                self.assertIsNotNone(file["downloadUrl"])
                self.assertEqual(
                    self.prepare_download(), {"success": True, "errors": []}
                )

    def test_member_keeps_provenance(self):
        self.client.force_login(self.member)
        dataset = self.query_public_dataset()

        self.assertEqual(dataset["workspace"], {"slug": self.workspace.slug})
        self.assertEqual(dataset["createdBy"], {"email": "superuser@blsq.org"})
        self.assertEqual(
            dataset["latestVersion"]["createdBy"], {"email": "superuser@blsq.org"}
        )
        authored_attribute = {
            "key": "description",
            "createdBy": {"email": "superuser@blsq.org"},
            "updatedBy": {"email": "superuser@blsq.org"},
        }
        self.assertEqual(dataset["attributes"], [authored_attribute])
        [file] = dataset["latestVersion"]["files"]["items"]
        self.assertEqual(file["attributes"], [authored_attribute])

    def test_visitor_reads_attributes_by_target_without_authors(self):
        target_id = encode_base_64(
            f"{self.file.id}:{ContentType.objects.get_for_model(DatasetVersionFile).id}"
        )
        self.client.force_login(self.outsider)
        r = self.run_query(
            """
            query MetadataAttributes($targetId: OpaqueID!) {
                metadataAttributes(targetId: $targetId) {
                    key createdBy { email } updatedBy { email }
                }
            }
            """,
            {"targetId": target_id},
        )

        self.assertEqual(r["data"]["metadataAttributes"], [self.ANONYMOUS_ATTRIBUTE])

    def test_only_public_datasets_have_a_permalink(self):
        self.set_visibility(DatasetVisibility.ORGANIZATION)
        for user in [None, self.member]:
            with self.subTest(user=user):
                self.client.logout()
                if user:
                    self.client.force_login(user)
                self.assertIsNone(self.query_public_dataset())

    def test_archived_workspace_takes_the_permalink_down(self):
        self.workspace.archived = True
        self.workspace.save()

        self.assertIsNone(self.query_public_dataset())
        self.assertEqual(
            self.prepare_download(), {"success": False, "errors": ["FILE_NOT_FOUND"]}
        )

    def test_lookups_by_id_open_public_datasets_to_anyone(self):
        query = """
            query Lookups($datasetId: ID!, $fileId: ID!) {
                dataset(id: $datasetId) { name }
                datasetVersionFile(id: $fileId) { filename }
            }
        """
        variables = {"datasetId": str(self.dataset.id), "fileId": str(self.file.id)}

        data = self.run_query(query, variables)["data"]
        self.assertEqual(data["dataset"], {"name": "Malaria"})
        self.assertIsNotNone(data["datasetVersionFile"])

        self.set_visibility(DatasetVisibility.ORGANIZATION)
        data = self.run_query(query, variables)["data"]
        self.assertIsNone(data["dataset"])
        self.assertIsNone(data["datasetVersionFile"])
        self.assertEqual(
            self.prepare_download(), {"success": False, "errors": ["FILE_NOT_FOUND"]}
        )

    def test_listings_leave_public_datasets_out(self):
        self.client.force_login(self.outsider)
        r = self.run_query("query { datasets { totalItems } }")

        self.assertEqual(r["data"]["datasets"]["totalItems"], 0)

    def test_service_principals_do_not_reach_public_datasets(self):
        other_workspace = create_workspace(
            self.superuser, name="Other Workspace", description=""
        )
        pipeline = Pipeline.objects.create(
            code="pipeline", name="Pipeline", workspace=other_workspace
        )
        pipeline_version = PipelineVersion.objects.create(
            pipeline=pipeline, version_number=1, zipfile=b"zip"
        )
        run = pipeline.run(
            self.superuser, pipeline_version, PipelineRunTrigger.MANUAL, {}
        )
        run.state = PipelineRunState.RUNNING
        run.save()
        token = Signer().sign_object(str(run.access_token))

        self.assertIsNone(
            self.query_public_dataset(headers={"HTTP_Authorization": f"Bearer {token}"})
        )
