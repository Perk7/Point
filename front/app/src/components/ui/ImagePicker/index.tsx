import React, { useState, useCallback, Dispatch, SetStateAction  } from 'react';
import Cropper from 'react-easy-crop';
import { Point, Area } from 'react-easy-crop';
import { useTranslation } from 'react-i18next';

import useMainStore from '../../../store/main';

import { Modal } from '../../ui/Modal';
import { Button } from '../../ui/Button';

import { handleConfirm } from './cropUtils';
import styles from './styles.module.css'

interface ImagePickerProps {
  imageSrc: string
  setImageSrc: Dispatch<SetStateAction<string>>
  global?: boolean
}

export const ImagePicker: React.FC<ImagePickerProps> = ({ imageSrc, setImageSrc, global=false }) => {
  const { setAvatar } = useMainStore()
  const [crop, setCrop] = useState<Point>({ x: 0, y: 0 });
  const [zoom, setZoom] = useState(1);
  const [croppedAreaPixels, setCroppedAreaPixels] = useState<Area|null>(null);
  const { t } = useTranslation();

  const onCropComplete = useCallback((_: Area, croppedAreaPixels: Area) => {
    setCroppedAreaPixels(croppedAreaPixels);
  }, []);

  const handleConfirmCallback = useCallback(() => {
    if (croppedAreaPixels)
        handleConfirm({imageSrc, croppedAreaPixels, setImageSrc, setAvatar})
  }, [imageSrc, croppedAreaPixels, setImageSrc, setAvatar])

  return (
    <Modal global={global}>
      <Cropper
        image={imageSrc}
        crop={crop} onCropChange={setCrop}
        zoom={zoom} minZoom={1} maxZoom={3} onZoomChange={setZoom}
        aspect={1} cropShape="round"
        onCropComplete={onCropComplete}
        classes={{ containerClassName: styles.cropper }}
      />
      <div className={styles.controlBlock}>
        <Button onClick={() => setImageSrc('')}>{t('Cancel')}</Button>
        <Button onClick={handleConfirmCallback}>{t('Confirm')}</Button>
      </div>
    </Modal>
  );
};