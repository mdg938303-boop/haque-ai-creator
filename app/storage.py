"""Optional S3-compatible storage (Cloudflare R2, AWS S3, etc.)."""
import boto3
from botocore.config import Config
from .core import *

def save(path, key):
    bucket = env("S3_BUCKET")
    if not (bucket and env("S3_ACCESS_KEY") and env("S3_SECRET_KEY")): raise Rejected("S3 storage সেট করা নেই")
    s3 = boto3.client("s3", endpoint_url=env("S3_ENDPOINT") or None, region_name=env("S3_REGION", "auto"),
        aws_access_key_id=env("S3_ACCESS_KEY"), aws_secret_access_key=env("S3_SECRET_KEY"), config=Config(signature_version="s3v4"))
    s3.upload_file(str(path), bucket, key, ExtraArgs={"ContentType": "video/mp4"})
    return s3.generate_presigned_url("get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=3600)
