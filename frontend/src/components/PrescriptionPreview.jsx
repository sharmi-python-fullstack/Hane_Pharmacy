import { useEffect, useState } from 'react';
import api from '../services/api';

export default function PrescriptionPreview({ id }) {
  const [image, setImage] = useState('');
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    let objectUrl;
    api.get(`/prescriptions/${id}/image/`, { responseType: 'blob', signal: controller.signal })
      .then(({ data }) => {
        if (controller.signal.aborted) return;
        objectUrl = URL.createObjectURL(data);
        setImage(objectUrl);
      })
      .catch(() => { if (!controller.signal.aborted) setFailed(true); });
    return () => {
      controller.abort();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [id]);

  if (failed) return <small>Image unavailable</small>;
  if (!image) return <small>Loading image…</small>;
  return <a href={image} target="_blank" rel="noreferrer" aria-label="Open full-size prescription image">
    <img src={image} alt="Uploaded prescription"/>
  </a>;
}
