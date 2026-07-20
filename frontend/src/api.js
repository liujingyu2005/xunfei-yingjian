import axios from 'axios'
import { ElMessage } from 'element-plus'

const api = axios.create({
  baseURL: '',
  timeout: 120000
})

// 统一错误拦截器
api.interceptors.response.use(
  (response) => response,
  (error) => {
    let msg = '请求失败'
    if (error.response) {
      const status = error.response.status
      const data = error.response.data
      const detail = data && (data.detail || data.message)
      msg = `服务器错误 ${status}${detail ? '：' + detail : ''}`
    } else if (error.request) {
      msg = '网络异常，无法连接到服务器'
    } else {
      msg = error.message || '请求失败'
    }
    ElMessage.error(msg)
    return Promise.reject(error)
  }
)

export default api
