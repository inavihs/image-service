# Image Service

This is a small backend service for uploading and managing images, similar to what an app like Instagram would use under the hood. Images are stored in S3 and the metadata (who uploaded it, when, description etc.) goes into DynamoDB. For local development I'm using LocalStack which runs both S3 and DynamoDB locally inside Docker, so no real AWS account is needed.

## Tech used

- Python / Django + Django REST Framework for the API
- AWS S3 for storing image files
- AWS DynamoDB for storing image metadata
- LocalStack to run S3 and DynamoDB locally
- moto to mock AWS in unit tests

## How to run locally

Make sure Docker is running first.

**Install dependencies**
```bash
pipenv install
pipenv shell
```

**Set up environment variables**
```bash
cp .env.example .env
```
The default values in `.env.example` already work with LocalStack, no changes needed.

**Start LocalStack**
```bash
docker-compose up -d
```
This starts a local container that emulates S3 and DynamoDB on port 4566.

**Create the S3 bucket and DynamoDB table**
```bash
python manage.py setup_localstack
```
Only need to run this once (or again if LocalStack was restarted and lost its state).

**Start the server**
```bash
python manage.py runserver
```
Now open `http://localhost:8080` — there's a simple UI to upload, list, view, download and delete images.

## API endpoints

| Method | Endpoint | What it does |
|---|---|---|
| POST | `/api/images/` | Upload an image with metadata |
| GET | `/api/images/` | List all images, optionally filter by `?username` and/or `?uploaded_after` |
| GET | `/api/images/<image_id>/` | Get image details and a pre-signed S3 download URL |
| DELETE | `/api/images/<image_id>/` | Delete an image from S3 and DynamoDB |

For full request and response details see `openapi.yml`.

## Running tests

Tests mock S3 and DynamoDB using `moto` so LocalStack doesn't need to be running.

```bash
python manage.py test images
```

Covers upload, list (with filters), get and delete — both success and error cases.
