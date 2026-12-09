/**
 * Grava audio do microfone e entrega um arquivo .wav (mono, 16 kHz, 16 bits).
 * O navegador grava em webm/ogg, que nao esta na lista padrao de anexos do Connect;
 * por isso o audio e decodificado e reescrito como WAV antes do envio.
 */
const TAXA = 16000

export class Gravador {
  private recorder: MediaRecorder | null = null
  private pedacos: Blob[] = []
  private stream: MediaStream | null = null
  inicio = 0

  async iniciar() {
    this.stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    this.pedacos = []
    this.recorder = new MediaRecorder(this.stream)
    this.recorder.ondataavailable = (e) => e.data.size && this.pedacos.push(e.data)
    this.recorder.start()
    this.inicio = Date.now()
  }

  cancelar() {
    this.recorder?.stop()
    this.liberar()
  }

  async parar(): Promise<{ arquivo: File; duracao: number }> {
    const recorder = this.recorder
    if (!recorder) throw new Error('gravação não iniciada')
    const fim = new Promise<void>((ok) => (recorder.onstop = () => ok()))
    recorder.stop()
    await fim
    this.liberar()
    const bruto = new Blob(this.pedacos, { type: recorder.mimeType })
    const decodificado = await new AudioContext().decodeAudioData(await bruto.arrayBuffer())
    const offline = new OfflineAudioContext(1, Math.ceil(decodificado.duration * TAXA), TAXA)
    const fonte = offline.createBufferSource()
    fonte.buffer = decodificado
    fonte.connect(offline.destination)
    fonte.start()
    const mono = await offline.startRendering()
    const nome = `audio-${new Date().toISOString().replace(/[:.]/g, '-')}.wav`
    return { arquivo: new File([paraWav(mono.getChannelData(0))], nome, { type: 'audio/wav' }), duracao: mono.duration }
  }

  private liberar() {
    this.stream?.getTracks().forEach((t) => t.stop())
    this.stream = null
    this.recorder = null
  }
}

function paraWav(amostras: Float32Array): ArrayBuffer {
  const buffer = new ArrayBuffer(44 + amostras.length * 2)
  const v = new DataView(buffer)
  const texto = (pos: number, s: string) => [...s].forEach((c, i) => v.setUint8(pos + i, c.charCodeAt(0)))
  texto(0, 'RIFF'); v.setUint32(4, 36 + amostras.length * 2, true); texto(8, 'WAVE')
  texto(12, 'fmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true)
  v.setUint32(24, TAXA, true); v.setUint32(28, TAXA * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true)
  texto(36, 'data'); v.setUint32(40, amostras.length * 2, true)
  amostras.forEach((a, i) => v.setInt16(44 + i * 2, Math.max(-1, Math.min(1, a)) * 0x7fff, true))
  return buffer
}
