import { createRouter, createWebHistory } from 'vue-router'
import QA from './views/QA.vue'
import Search from './views/Search.vue'
import Documents from './views/Documents.vue'

const routes = [
  { path: '/', name: 'qa', component: QA, meta: { title: '问答对话' } },
  { path: '/qa', name: 'qa-alt', component: QA, meta: { title: '问答对话' } },
  { path: '/search', name: 'search', component: Search, meta: { title: '检索测试' } },
  { path: '/documents', name: 'documents', component: Documents, meta: { title: '文档管理' } }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
