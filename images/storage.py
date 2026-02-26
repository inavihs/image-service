import uuid
import boto3
from datetime import datetime, timezone
from django.conf import settings
from boto3.dynamodb.conditions import Attr


def _s3():
    kwargs = dict(
        region_name=settings.AWS_DEFAULT_REGION,
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
    )
    if settings.AWS_ENDPOINT_URL:
        kwargs['endpoint_url'] = settings.AWS_ENDPOINT_URL
    return boto3.client('s3', **kwargs)


def _dynamo_table():
    kwargs = dict(
        region_name=settings.AWS_DEFAULT_REGION,
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
    )
    if settings.AWS_ENDPOINT_URL:
        kwargs['endpoint_url'] = settings.AWS_ENDPOINT_URL
    resource = boto3.resource('dynamodb', **kwargs)
    return resource.Table(settings.DYNAMODB_TABLE_NAME)


def upload_image(file_obj, original_filename, username, image_description=''):
    image_id = str(uuid.uuid4())
    ext = original_filename.rsplit('.', 1)[-1].lower() if '.' in original_filename else 'jpg'
    s3_key = f'{image_id}.{ext}'

    size = getattr(file_obj, 'size', 0)
    content_type = getattr(file_obj, 'content_type', 'image/jpeg')

    _s3().upload_fileobj(file_obj, settings.S3_BUCKET_NAME, s3_key)

    item = {
        'image_id': image_id,
        'filename': original_filename,
        's3_key': s3_key,
        'username': username,
        'image_description': image_description,
        'uploaded_at': datetime.now(timezone.utc).isoformat(),
        'size': size,
        'content_type': content_type,
    }
    _dynamo_table().put_item(Item=item)
    return item


def list_images(username=None, uploaded_after=None):
    table = _dynamo_table()
    filter_expr = None

    if username:
        filter_expr = Attr('username').eq(username)
    if uploaded_after:
        date_filter = Attr('uploaded_at').gte(uploaded_after)
        filter_expr = filter_expr & date_filter if filter_expr else date_filter

    if filter_expr is not None:
        result = table.scan(FilterExpression=filter_expr)
    else:
        result = table.scan()

    return result.get('Items', [])


def get_image(image_id):
    resp = _dynamo_table().get_item(Key={'image_id': image_id})
    item = resp.get('Item')
    if not item:
        return None, None

    url = _s3().generate_presigned_url(
        'get_object',
        Params={'Bucket': settings.S3_BUCKET_NAME, 'Key': item['s3_key']},
        ExpiresIn=3600,
    )
    return item, url


def delete_image(image_id):
    table = _dynamo_table()
    resp = table.get_item(Key={'image_id': image_id})
    item = resp.get('Item')
    if not item:
        return False

    _s3().delete_object(Bucket=settings.S3_BUCKET_NAME, Key=item['s3_key'])
    table.delete_item(Key={'image_id': image_id})
    return True
