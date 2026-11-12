import { photoSrc, useDeletePhoto, useUploadPhotos, type Photo, type PhotoKind } from '../../api/items'
import { ErrorText, SectionTitle } from '../../components/ui'
import { AddPhotosButton } from './PhotoPicker'

/** Photos de la pièce, ou justificatifs d'achat (captures de la conversation, reçu). */
export function PhotosSection({
  itemId,
  photos,
  kind,
  readOnly,
}: {
  itemId: number
  photos: Photo[]
  kind: PhotoKind
  readOnly: boolean
}) {
  const upload = useUploadPhotos(itemId)
  const remove = useDeletePhoto(itemId)
  const shown = photos.filter((photo) => photo.kind === kind)
  const isProof = kind === 'justificatif'

  if (readOnly && shown.length === 0) return null

  return (
    <section>
      <SectionTitle>{isProof ? "Justificatifs d'achat" : 'Photos'}</SectionTitle>
      {isProof && shown.length === 0 && (
        <p className="mt-2 text-sm text-stone-600 dark:text-stone-400">
          Capture de la conversation, reçu… Facultatif.
        </p>
      )}
      <div className="-mx-4 mt-3 flex gap-2 overflow-x-auto px-4">
        {shown.map((photo) => (
          <div key={photo.id} className={`relative shrink-0 ${isProof ? 'size-24' : 'size-56 sm:size-64'}`}>
            <a href={photoSrc(photo.url)} target="_blank" rel="noreferrer">
              <img
                src={photoSrc(photo.url)}
                alt={isProof ? 'Justificatif' : 'Photo de la pièce'}
                loading="lazy"
                className="size-full rounded-lg object-cover"
              />
            </a>
            {!readOnly && (
              <button
                type="button"
                aria-label="Supprimer cette photo"
                disabled={remove.isPending}
                onClick={() => {
                  if (window.confirm('Supprimer cette photo ?')) remove.mutate(photo.id)
                }}
                className="absolute top-1 right-1 flex size-8 items-center justify-center rounded-full bg-stone-900/80 text-sm font-bold text-white"
              >
                ✕
              </button>
            )}
          </div>
        ))}
        {!readOnly && (
          <AddPhotosButton
            label={upload.isPending ? 'Envoi…' : isProof ? 'Capture' : 'Photo'}
            disabled={upload.isPending}
            onFiles={(files) => upload.mutate({ files, kind })}
          />
        )}
      </div>
      <div className="mt-2">
        <ErrorText error={upload.error ?? remove.error} />
      </div>
    </section>
  )
}
