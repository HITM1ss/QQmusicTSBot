import { createApp } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'
import '../style.css'
import SettingsSidebarPreview from './SettingsSidebarPreview.vue'
import { initializeTheme } from '../theme'
import { initializeStyle } from '../appConfig'

const router = createRouter({
  history: createMemoryHistory(),
  routes: [{ path: '/:pathMatch(.*)*', component: { render: () => null } }],
})

initializeTheme()
initializeStyle()
const application = createApp(SettingsSidebarPreview).use(router)
await router.replace('/search')
await router.isReady()
application.mount('#preview')
