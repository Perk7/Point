import { Dispatch, SetStateAction } from "react";
import { Area } from "react-easy-crop";

interface functionArgs {
  imageSrc: string, croppedAreaPixels: Area,
  setImageSrc: Dispatch<SetStateAction<string>>
  setAvatar: (_: Blob|null) => void
}

export async function handleConfirm({imageSrc, croppedAreaPixels, setAvatar, setImageSrc}: functionArgs) {
  if (!imageSrc || !croppedAreaPixels) return;

  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');

  const image = new Image();
  image.src = imageSrc;
  await new Promise((resolve) => (image.onload = resolve));

  canvas.width = croppedAreaPixels.width;
  canvas.height = croppedAreaPixels.height;
  ctx?.beginPath();
  ctx?.arc(
    croppedAreaPixels.width / 2,
    croppedAreaPixels.height / 2,
    Math.min(croppedAreaPixels.width, croppedAreaPixels.height) / 2,
    0,
    Math.PI * 2
  );
  ctx?.clip();

  ctx?.drawImage(
    image,
    croppedAreaPixels.x,
    croppedAreaPixels.y,
    croppedAreaPixels.width,
    croppedAreaPixels.height,
    0,
    0,
    croppedAreaPixels.width,
    croppedAreaPixels.height
  );

  canvas.toBlob(async (blob) => {
    if (blob)
      setAvatar(blob);

  }, 'image/png');
  
  setImageSrc('');
}