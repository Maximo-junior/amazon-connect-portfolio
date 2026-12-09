import { createRouter, createWebHistory } from 'vue-router'
import AtendimentoView from '../views/AtendimentoView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [{ path: '/', name: 'atendimento', component: AtendimentoView }],
})

export default router
