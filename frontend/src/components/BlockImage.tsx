import { useEffect, useState } from "react";

import { api } from "../api";

/** A block's reference picture. Images need the sign-in header, so they load as object URLs. */
export default function BlockImage({ blockId, imageId, className, alt }: {
  blockId: number; imageId: number; className?: string; alt: string;
}) {
  const [url, setUrl] = useState<string | null>(null);

  useEffect(() => {
    let live = true, made: string | null = null;
    api.blockImageUrl(blockId, imageId).then((u) => { made = u; if (live) setUrl(u); else URL.revokeObjectURL(u); }).catch(() => {});
    return () => { live = false; if (made) URL.revokeObjectURL(made); };
  }, [blockId, imageId]);

  return url ? <img src={url} alt={alt} className={className} /> : <span className={className} />;
}
