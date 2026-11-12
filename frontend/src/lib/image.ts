// Réduit les photos avant l'envoi : une photo de téléphone pèse plusieurs Mo, inutile ici.

const MAX_SIDE = 1600
const QUALITY = 0.85

/** Renvoie une copie JPEG d'au plus 1600 px de côté. En cas d'échec, le fichier d'origine. */
export async function shrinkImage(file: File): Promise<Blob> {
  try {
    const bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' })
    const scale = Math.min(1, MAX_SIDE / Math.max(bitmap.width, bitmap.height))
    const canvas = document.createElement('canvas')
    canvas.width = Math.round(bitmap.width * scale)
    canvas.height = Math.round(bitmap.height * scale)
    const context = canvas.getContext('2d')
    if (!context) return file
    context.drawImage(bitmap, 0, 0, canvas.width, canvas.height)
    bitmap.close()
    const blob = await new Promise<Blob | null>((resolve) =>
      canvas.toBlob(resolve, 'image/jpeg', QUALITY),
    )
    return blob ?? file
  } catch {
    return file
  }
}
