import os
from typing import Optional

from fastapi import UploadFile
import aioboto3
from dotenv import load_dotenv

load_dotenv()

class CloudApi:
    """
    The class provides methods to save, list (get) and delete avatars stored
    under the `chat_avatars/` prefix in the configured S3 bucket.
    """

    def __init__(self) -> None:
        self.session = aioboto3.session.Session()
        self.bucket = 'point-media'
        self.s3_args = {
            'service_name':'s3',
            'endpoint_url': os.getenv('CLOUD_HOST'),
            'aws_access_key_id': os.getenv('CLOUD_ID'),
            'aws_secret_access_key': os.getenv('CLOUD_KEY')
        }

    async def save_chat_avatar(self, chat_id: str, file: UploadFile) -> Optional[str]:
        """ Save an uploaded avatar for a chat and return a presigned URL """
        ext = file.content_type.split("/")[1] if len(file.content_type.split("/")) == 2 else "png"
        key = f"chat_avatars/{chat_id}.{ext}"

        await self.delete_chat_avatar(chat_id)
        async with self.session.client(**self.s3_args) as s3:
            try:
                await s3.head_object(Bucket=self.bucket, Key=key)
                await s3.delete_object(Bucket=self.bucket, Key=key)
            except s3.exceptions.ClientError:
                pass

            file_content = await file.read()

            try:
                await s3.put_object(Bucket=self.bucket, Key=key, Body=file_content, ContentType=file.content_type)
            except Exception:
                return None

            return await self.get_chat_avatar(f"{chat_id}.{ext}")

    async def get_chat_avatar(self, chat_id: str) -> Optional[str]:
        """ Return a presigned URL for the first avatar matching chat_id """
        prefix = f"chat_avatars/{chat_id}"
        async with self.session.client(**self.s3_args) as s3:
            response = await s3.list_objects_v2(Bucket=self.bucket, Prefix=prefix)
            if 'Contents' in response and response['Contents']:
                key = response['Contents'][0]['Key']
                url = await s3.generate_presigned_url(
                    "get_object", Params={"Bucket": self.bucket, "Key": key}, ExpiresIn=3600 * 24 * 365 * 10
                )
                return url
            return None

    async def delete_chat_avatar(self, chat_id: str) -> bool:
        """ Delete any avatar objects associated with a chat """
        prefix = f"chat_avatars/{chat_id}"
        async with self.session.client(**self.s3_args) as s3:
            response = await s3.list_objects_v2(Bucket=self.bucket, Prefix=prefix)
        
            if 'Contents' in response and response['Contents']:
                for obj in response['Contents']:
                    key = obj['Key']
                    await s3.delete_object(Bucket=self.bucket, Key=key)
                return True
            return False