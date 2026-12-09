<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue'
import { duracaoLegivel } from '@/utils/anexos'

const props = defineProps<{ url?: string; duracaoInicial?: number; saida?: boolean }>()
const audio = ref<HTMLAudioElement | null>(null)
const tocando = ref(false)
const atual = ref(0)
const total = ref(props.duracaoInicial ?? 0)
const velocidade = ref(1)

function alternar() {
  if (!audio.value) return
  if (tocando.value) audio.value.pause()
  else void audio.value.play()
}
function mudarVelocidade() {
  velocidade.value = velocidade.value === 1 ? 1.5 : velocidade.value === 1.5 ? 2 : 1
  if (audio.value) audio.value.playbackRate = velocidade.value
}
function buscar(e: MouseEvent) {
  const alvo = e.currentTarget as HTMLElement
  if (!audio.value || !total.value) return
  audio.value.currentTime = ((e.clientX - alvo.getBoundingClientRect().left) / alvo.clientWidth) * total.value
}
function aoCarregar() {
  if (audio.value && isFinite(audio.value.duration)) total.value = audio.value.duration
}
onBeforeUnmount(() => audio.value?.pause())
</script>

<template>
  <div class="player" :class="{ saida }">
    <button class="play" :disabled="!url" :title="tocando ? 'Pausar' : 'Ouvir'" @click="alternar">
      <svg v-if="!tocando" viewBox="0 0 24 24" width="26" height="26"><path fill="currentColor" d="M8 5v14l11-7z" /></svg>
      <svg v-else viewBox="0 0 24 24" width="26" height="26"><path fill="currentColor" d="M6 5h4v14H6zm8 0h4v14h-4z" /></svg>
    </button>
    <div class="trilha" @click="buscar">
      <div class="barra"><div class="cheio" :style="{ width: total ? `${(atual / total) * 100}%` : '0%' }"></div></div>
      <span class="tempo">{{ duracaoLegivel(tocando || atual ? atual : total) }}</span>
    </div>
    <button class="vel" @click="mudarVelocidade">{{ velocidade }}x</button>
    <audio
      ref="audio"
      :src="url"
      preload="metadata"
      @play="tocando = true"
      @pause="tocando = false"
      @ended="(tocando = false), (atual = 0)"
      @timeupdate="atual = audio?.currentTime ?? 0"
      @loadedmetadata="aoCarregar"
    ></audio>
  </div>
</template>

<style scoped>
.player { display: flex; align-items: center; gap: 10px; width: 280px; padding: 4px 2px 0; }
.play { border: 0; background: transparent; color: #54656f; cursor: pointer; display: grid; place-items: center; padding: 0; }
.play:disabled { opacity: .4; cursor: default; }
.trilha { flex: 1; cursor: pointer; padding-top: 10px; }
.barra { height: 4px; border-radius: 2px; background: #c9d1d5; overflow: hidden; }
.saida .barra { background: #b4d8ae; }
.cheio { height: 100%; background: var(--wa-verde); }
.tempo { font-size: 11px; color: var(--wa-texto-sec); display: block; margin-top: 4px; }
.vel { border: 0; background: #fff; color: #54656f; font-size: 12px; font-weight: 600; border-radius: 12px; padding: 3px 8px; cursor: pointer; }
.saida .vel { background: #c6f0bd; }
</style>
