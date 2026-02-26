import boto3
from botocore.exceptions import ClientError
from django.core.management.base import BaseCommand
from django.conf import settings


class Command(BaseCommand):
    help = "Creates the S3 bucket and DynamoDB table in LocalStack"

    def handle(self, *args, **options):
        endpoint = settings.AWS_ENDPOINT_URL
        region = settings.AWS_DEFAULT_REGION
        key_id = settings.AWS_ACCESS_KEY_ID
        secret = settings.AWS_SECRET_ACCESS_KEY

        s3 = boto3.client(
            "s3",
            endpoint_url=endpoint,
            region_name=region,
            aws_access_key_id=key_id,
            aws_secret_access_key=secret,
        )
        bucket = settings.S3_BUCKET_NAME
        try:
            s3.create_bucket(Bucket=bucket)
            self.stdout.write(self.style.SUCCESS(f'S3 bucket "{bucket}" created'))
        except ClientError as e:
            if e.response["Error"]["Code"] == "BucketAlreadyOwnedByYou":
                self.stdout.write(f'S3 bucket "{bucket}" already exists, skipping')
            else:
                raise

        dynamodb = boto3.client(
            "dynamodb",
            endpoint_url=endpoint,
            region_name=region,
            aws_access_key_id=key_id,
            aws_secret_access_key=secret,
        )
        table = settings.DYNAMODB_TABLE_NAME
        try:
            dynamodb.create_table(
                TableName=table,
                KeySchema=[
                    {"AttributeName": "image_id", "KeyType": "HASH"},
                ],
                AttributeDefinitions=[
                    {"AttributeName": "image_id", "AttributeType": "S"},
                ],
                BillingMode="PAY_PER_REQUEST",
            )
            self.stdout.write(self.style.SUCCESS(f'DynamoDB table "{table}" created'))
        except ClientError as e:
            if e.response["Error"]["Code"] == "ResourceInUseException":
                self.stdout.write(f'DynamoDB table "{table}" already exists, skipping')
            else:
                raise

        self.stdout.write(
            self.style.SUCCESS("Setup complete. You can now start the server.")
        )
