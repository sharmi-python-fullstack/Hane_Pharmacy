import { useRef, useState } from 'react';
import { Upload } from 'lucide-react';
import toast from 'react-hot-toast';
import api, { endpointError } from '../services/api';

const MAX_FILE_SIZE = 10 * 1024 * 1024;
const ACCEPTED_TYPES = new Set(['image/jpeg', 'image/png', 'image/webp']);
const ACCEPTED_EXTENSION = /\.(jpe?g|png|webp)$/i;

export default function PrescriptionUploadForm({ onUploaded }) {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const fileInput = useRef(null);

  const chooseFile = event => {
    const selected = event.target.files?.[0];
    if (!selected) {
      setFile(null);
      return;
    }
    if (selected.size > MAX_FILE_SIZE) {
      event.target.value = '';
      setFile(null);
      toast.error('Choose an image smaller than 10 MB.');
      return;
    }
    if (!ACCEPTED_TYPES.has(selected.type) && !ACCEPTED_EXTENSION.test(selected.name)) {
      event.target.value = '';
      setFile(null);
      toast.error('Use a JPG, PNG, or WebP image.');
      return;
    }
    setFile(selected);
  };

  const upload = async () => {
    if (!file || uploading) return;
    const formData = new FormData();
    formData.append('image', file, file.name);
    setUploading(true);
    try {
      const { data } = await api.post('/prescriptions/', formData);
      setFile(null);
      if (fileInput.current) fileInput.current.value = '';
      await onUploaded?.(data);
      toast.success('Prescription uploaded for pharmacist review.');
    } catch (error) {
      toast.error(endpointError(error));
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
        {uploading ? 'Uploading…' : 'Upload'}
      </button>
    </div>
  );
}
