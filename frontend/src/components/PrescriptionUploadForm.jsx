import { useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload } from 'lucide-react';
import toast from 'react-hot-toast';
import api, { endpointError } from '../services/api';

const MAX_FILE_SIZE = 10 * 1024 * 1024;
const ACCEPTED_TYPES = new Set(['image/jpeg', 'image/png', 'image/webp']);
const ACCEPTED_EXTENSION = /\.(jpe?g|png|webp)$/i;

/**
 * Props:
 *   onUploaded(prescription)  — called after a successful upload
 *   redirectToCheckout        — when true, the submit button reads "Upload & go to checkout"
 *                               and navigates to /checkout after upload
 */
export default function PrescriptionUploadForm({ onUploaded, redirectToCheckout = false }) {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState('');
  const fileInput = useRef(null);
  const nav = useNavigate();

  const chooseFile = event => {
    const selected = event.target.files?.[0];
    if (!selected) {
      setFile(null);
      setUploadError('');
      return;
    }
    if (selected.size > MAX_FILE_SIZE) {
      event.target.value = '';
      setFile(null);
      const message = 'Choose an image smaller than 10 MB.';
      setUploadError(message);
      toast.error(message);
      return;
    }
    if (!ACCEPTED_TYPES.has(selected.type) && !ACCEPTED_EXTENSION.test(selected.name)) {
      event.target.value = '';
      setFile(null);
      const message = 'Use a JPG, PNG, or WebP image.';
      setUploadError(message);
      toast.error(message);
      return;
    }
    setUploadError('');
    setFile(selected);
  };

  const upload = async () => {
    if (!file || uploading) return;
    const formData = new FormData();
    formData.append('image', file, file.name);
    setUploadError('');
    setUploading(true);
    try {
      const { data } = await api.post('/prescriptions/', formData, { timeout: 60000 });
      setFile(null);
      setUploadError('');
      if (fileInput.current) fileInput.current.value = '';
      await onUploaded?.(data);
      toast.success('Prescription uploaded for pharmacist review.');
      if (redirectToCheckout) {
        nav('/checkout');
      }
    } catch (error) {
      const message = error?.code === 'ECONNABORTED'
        ? 'Upload timed out. Check your prescription list before trying again.'
        : endpointError(error);
      setUploadError(message);
      toast.error(message);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="upload-form">
      <Upload/>
      <div>
        <b>Upload a clear prescription image</b>
        <p>Choose a JPG, PNG, or WebP image up to 10 MB. A pharmacist makes the approval decision.</p>
        {file && <small>{file.name}</small>}
      </div>
      <input
        ref={fileInput}
        type="file"
        accept="image/jpeg,image/png,image/webp,.jpg,.jpeg,.png,.webp"
        aria-label="Select prescription image"
        onChange={chooseFile}
      />
      <button className="primary-btn" type="button" disabled={!file || uploading} onClick={upload}>
        {uploading
          ? 'Uploading…'
          : redirectToCheckout
            ? 'Upload & go to checkout'
            : 'Upload'}
      </button>
      {uploadError && <p role="alert" style={{ flexBasis: '100%', color: '#b91c1c', margin: 0 }}>{uploadError}</p>}
    </div>
  );
}
