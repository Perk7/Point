import os
from typing import Optional
from fastapi import UploadFile
import aioboto3
from dotenv import load_dotenv

load_dotenv()

class CloudAPI:
    def __init__(self):
        self.session = aioboto3.session.Session()
        self.bucket = 'point-media'
        self.s3_args = {
            'service_name':'s3',
            'endpoint_url': os.getenv('CLOUD_HOST'),
            'aws_access_key_id': os.getenv('CLOUD_ID'),
            'aws_secret_access_key': os.getenv('CLOUD_KEY')
        }
    
    async def save_avatar(self, email: str, file: UploadFile) -> Optional[str]:
        ext = file.content_type.split('/')[1] if len(file.content_type.split('/')) == 2 else 'png'
        key = f"avatars/{email}.{ext}"

        async with self.session.client(**self.s3_args) as s3:
            try:
                await s3.head_object(Bucket=self.bucket, Key=key)
                await s3.delete_object(Bucket=self.bucket, Key=key)
            except s3.exceptions.ClientError as e:
                pass

            file_content = await file.read()

            try:
                await s3.put_object(
                    Bucket=self.bucket,
                    Key=key,
                    Body=file_content,
                    ContentType=file.content_type
                )
            except:
                return None
            return await self._get_avatar(key)

    async def get_avatar(self, email: str) -> Optional[str]:
        prefix = f"avatars/{email}"
        return await self._get_avatar(prefix)
    
    async def delete_avatar(self, email: str) -> bool:
        prefix = f"avatars/{email}"
        async with self.session.client(**self.s3_args) as s3:
            response = await s3.list_objects_v2(Bucket=self.bucket, Prefix=prefix)
        
            if 'Contents' in response and response['Contents']:
                for obj in response['Contents']:
                    key = obj['Key']
                    await s3.delete_object(Bucket=self.bucket, Key=key)
                return True
            return False
    
    async def _get_avatar(self, prefix: str) -> Optional[str]:
        async with self.session.client(**self.s3_args) as s3:
            response = await s3.list_objects_v2(Bucket=self.bucket, Prefix=prefix)
            if 'Contents' in response and response['Contents']:
                key = response['Contents'][0]['Key']
                url = await s3.generate_presigned_url(
                    'get_object',
                    Params={'Bucket': self.bucket, 'Key': key},
                    ExpiresIn=3600*24*365*10
                )
                return url
            else:
                return None