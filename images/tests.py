import io
from unittest.mock import patch

import boto3
import moto
from django.test import SimpleTestCase, Client
from django.conf import settings


def _create_bucket(s3_client):
    s3_client.create_bucket(Bucket=settings.S3_BUCKET_NAME)


def _create_table(dynamo_resource):
    dynamo_resource.create_table(
        TableName=settings.DYNAMODB_TABLE_NAME,
        KeySchema=[{'AttributeName': 'image_id', 'KeyType': 'HASH'}],
        AttributeDefinitions=[{'AttributeName': 'image_id', 'AttributeType': 'S'}],
        BillingMode='PAY_PER_REQUEST',
    )


class AWSMockTestCase(SimpleTestCase):

    def setUp(self):
        self._endpoint_patch = patch.object(settings, 'AWS_ENDPOINT_URL', new=None)
        self._endpoint_patch.start()

        self.mock_s3 = moto.mock_s3()
        self.mock_dynamo = moto.mock_dynamodb()
        self.mock_s3.start()
        self.mock_dynamo.start()

        _create_bucket(boto3.client('s3', region_name='us-east-1'))
        _create_table(boto3.resource('dynamodb', region_name='us-east-1'))

        self.client = Client()

    def tearDown(self):
        self.mock_s3.stop()
        self.mock_dynamo.stop()
        self._endpoint_patch.stop()

    def _upload(self, username='alice', image_description=''):
        image_data = io.BytesIO(b'fake-image-content')
        image_data.name = 'photo.jpg'
        return self.client.post(
            '/api/images/',
            {'image': image_data, 'username': username, 'image_description': image_description},
            format='multipart',
        )


class UploadImageTests(AWSMockTestCase):

    def test_upload_success(self):
        """POST with image + username should return 201 and the image metadata."""
        response = self._upload(username='alice', image_description='my photo')
        self.assertEqual(response.status_code, 201)

        body = response.json()
        self.assertEqual(body['username'], 'alice')
        self.assertEqual(body['image_description'], 'my photo')
        self.assertIn('image_id', body)
        self.assertIn('uploaded_at', body)

    def test_upload_missing_image(self):
        """POST without an image file should return 400."""
        response = self.client.post('/api/images/', {'username': 'alice'}, format='multipart')
        self.assertEqual(response.status_code, 400)
        self.assertIn('error', response.json())

    def test_upload_missing_username(self):
        """POST without a username should return 400."""
        image_data = io.BytesIO(b'fake-image-content')
        image_data.name = 'photo.jpg'
        response = self.client.post('/api/images/', {'image': image_data}, format='multipart')
        self.assertEqual(response.status_code, 400)
        self.assertIn('error', response.json())


class ListImagesTests(AWSMockTestCase):

    def setUp(self):
        super().setUp()
        self._upload(username='alice', image_description='first')
        self._upload(username='bob', image_description='second')
        self._upload(username='alice', image_description='third')

    def test_list_all(self):
        """GET with no filters should return all 3 uploaded images."""
        response = self.client.get('/api/images/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 3)

    def test_filter_by_username(self):
        """GET ?username=alice should return only alice's 2 images."""
        response = self.client.get('/api/images/?username=alice')
        self.assertEqual(response.status_code, 200)
        results = response.json()
        self.assertEqual(len(results), 2)
        for item in results:
            self.assertEqual(item['username'], 'alice')

    def test_filter_by_uploaded_after_past_date(self):
        """GET ?uploaded_after=<past date> should include all images."""
        response = self.client.get('/api/images/?uploaded_after=2000-01-01T00:00:00')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 3)

    def test_filter_by_uploaded_after_future_date(self):
        """GET ?uploaded_after=<future date> should return nothing."""
        response = self.client.get('/api/images/?uploaded_after=2099-01-01T00:00:00')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 0)

    def test_filter_username_and_date_combined(self):
        """Both ?username and ?uploaded_after can be combined."""
        response = self.client.get('/api/images/?username=bob&uploaded_after=2000-01-01')
        self.assertEqual(response.status_code, 200)
        results = response.json()
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['username'], 'bob')


class GetImageTests(AWSMockTestCase):

    def setUp(self):
        super().setUp()
        response = self._upload(username='alice', image_description='hello')
        self.image_id = response.json()['image_id']

    def test_get_existing_image(self):
        """GET /<id>/ should return metadata and a presigned download URL."""
        response = self.client.get(f'/api/images/{self.image_id}/')
        self.assertEqual(response.status_code, 200)

        body = response.json()
        self.assertEqual(body['image_id'], self.image_id)
        self.assertEqual(body['username'], 'alice')
        self.assertIn('url', body)

    def test_get_nonexistent_image(self):
        """GET with an ID that does not exist should return 404."""
        response = self.client.get('/api/images/does-not-exist/')
        self.assertEqual(response.status_code, 404)
        self.assertIn('error', response.json())


class DeleteImageTests(AWSMockTestCase):

    def setUp(self):
        super().setUp()
        response = self._upload(username='alice')
        self.image_id = response.json()['image_id']

    def test_delete_existing_image(self):
        """DELETE /<id>/ should remove the image; subsequent GET returns 404."""
        response = self.client.delete(f'/api/images/{self.image_id}/')
        self.assertEqual(response.status_code, 204)

        get_response = self.client.get(f'/api/images/{self.image_id}/')
        self.assertEqual(get_response.status_code, 404)

    def test_delete_nonexistent_image(self):
        """DELETE with an unknown ID should return 404."""
        response = self.client.delete('/api/images/does-not-exist/')
        self.assertEqual(response.status_code, 404)
        self.assertIn('error', response.json())
