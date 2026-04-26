<template>
  <div class="agent-prompt-settings">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-content">
        <div class="title-section">
          <h1 class="page-title">
            <el-icon class="title-icon"><EditPen /></el-icon>
            分析师提示词
          </h1>
          <p class="page-description">
            自定义各分析师的系统提示词，打造专属的分析风格与策略
          </p>
        </div>
      </div>
    </div>

    <!-- 操作栏 -->
    <el-card class="action-card" shadow="hover">
      <div class="action-bar">
        <div class="action-group">
          <span class="action-label">模板切换</span>
          <el-select
            v-model="activeTemplateName"
            placeholder="选择模板"
            size="default"
            style="width: 200px"
            clearable
          >
            <el-option
              v-for="name in allTemplateNames"
              :key="name"
              :label="name"
              :value="name"
            />
          </el-select>
          <el-button
            type="primary"
            size="default"
            @click="applyTemplate"
            :disabled="!activeTemplateName"
          >
            一键切换
          </el-button>
          <el-button
            v-if="activeTemplateName && activeTemplateName !== '默认模板'"
            type="danger"
            plain
            size="default"
            @click="deleteTemplate"
          >
            删除模板
          </el-button>
        </div>

        <el-divider direction="vertical" />

        <div class="action-group">
          <span class="action-label">保存模板</span>
          <el-input
            v-model="newTemplateName"
            placeholder="模板名称"
            size="default"
            style="width: 180px"
            clearable
            @keyup.enter="saveTemplate"
          />
          <el-button type="success" size="default" @click="saveTemplate">
            保存模板
          </el-button>
        </div>

        <el-divider direction="vertical" />

        <div class="action-group">
          <el-button type="primary" size="default" @click="saveCurrent">
            <el-icon><Check /></el-icon>
            保存
          </el-button>
          <el-button size="default" @click="resetToDefaults">
            <el-icon><RefreshLeft /></el-icon>
            恢复默认
          </el-button>
        </div>
      </div>
    </el-card>

    <!-- 提示词编辑区 -->
    <div class="prompt-editors">
      <el-row :gutter="24">
        <el-col
          v-for="analyst in ANALYSTS"
          :key="analyst.id"
          :span="12"
          class="analyst-col"
        >
          <el-card class="analyst-card" shadow="hover">
            <template #header>
              <div class="analyst-header">
                <div class="analyst-info">
                  <el-icon class="analyst-icon" :size="22">
                    <component :is="analyst.icon" />
                  </el-icon>
                  <div class="analyst-title">
                    <span class="analyst-name">{{ analyst.name }}</span>
                    <span class="analyst-desc">{{ analyst.description }}</span>
                  </div>
                </div>
                <el-select
                  v-model="agentPrompts[analyst.id].mode"
                  size="small"
                  style="width: 100px"
                >
                  <el-option label="追加" value="append" />
                  <el-option label="覆盖" value="override" />
                </el-select>
              </div>
            </template>

            <div class="prompt-editor">
              <el-input
                v-model="agentPrompts[analyst.id].text"
                type="textarea"
                :autosize="{ minRows: 12, maxRows: 24 }"
                :placeholder="`编辑 ${analyst.name} 的提示词...`"
              />
              <div class="prompt-footer">
                <el-tag
                  :type="agentPrompts[analyst.id].mode === 'override' ? 'warning' : 'info'"
                  size="small"
                >
                  {{ agentPrompts[analyst.id].mode === 'override' ? '覆盖模式' : '追加模式' }}
                </el-tag>
                <span class="char-count">
                  {{ agentPrompts[analyst.id].text.length }} 字符
                </span>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <!-- 说明卡片 -->
    <el-card class="tips-card" shadow="never">
      <template #header>
        <div class="tips-header">
          <el-icon><InfoFilled /></el-icon>
          <span>使用说明</span>
        </div>
      </template>
      <div class="tips-content">
        <ul>
          <li><strong>覆盖模式</strong>：完全替换系统默认提示词，使用您自定义的内容作为系统提示。</li>
          <li><strong>追加模式</strong>：在系统默认提示词之后，追加您输入的内容作为补充要求。</li>
          <li><strong>保存</strong>：将当前编辑的内容保存为当前生效配置，后续分析任务将使用此配置。</li>
          <li><strong>保存模板</strong>：将当前所有分析师的提示词保存为一个命名模板，方便后续一键切换。</li>
          <li><strong>一键切换</strong>：从已保存的模板（含"默认模板"）中选择一个，覆盖当前编辑区内容。</li>
          <li>提示词中的【】括号内容为系统占位符，在实际分析时会自动替换为对应数据。</li>
        </ul>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  EditPen,
  Check,
  RefreshLeft,
  InfoFilled
} from '@element-plus/icons-vue'
import { analysisApi } from '@/api/analysis'
import { ANALYSTS } from '@/constants/analysts'
import type { AgentPromptOverrides } from '@/api/analysis'

interface AnalystPromptState {
  text: string
  mode: 'append' | 'override'
}

// LocalStorage keys
const CURRENT_CONFIG_KEY = 'agent_prompt_current_config_v2'
const TEMPLATES_KEY = 'analysis_prompt_templates'
const ACTIVE_TEMPLATE_KEY = 'analysis_prompt_template_active'

// 数据
const defaultPrompts = ref<Record<string, string>>({})
const agentPrompts = reactive<Record<string, AnalystPromptState>>({
  market: { text: '', mode: 'override' },
  fundamentals: { text: '', mode: 'override' },
  news: { text: '', mode: 'override' },
  social: { text: '', mode: 'override' }
})

type AnalystId = 'market' | 'fundamentals' | 'news' | 'social'
const ANALYST_IDS: AnalystId[] = ['market', 'fundamentals', 'news', 'social']

const promptTemplates = ref<Record<string, AgentPromptOverrides>>({})
const activeTemplateName = ref('')
const newTemplateName = ref('')
const loading = ref(false)

// 计算属性
const allTemplateNames = computed(() => {
  const names = Object.keys(promptTemplates.value)
  return ['默认模板', ...names]
})

// 从后端获取默认提示词
const fetchDefaultPrompts = async () => {
  loading.value = true
  try {
    const response = await analysisApi.getDefaultPrompts()
    if (response.success && response.data) {
      defaultPrompts.value = response.data
    }
  } catch (error) {
    console.error('获取默认提示词失败:', error)
    ElMessage.error('获取默认提示词失败')
  } finally {
    loading.value = false
  }
}

// 加载当前生效配置
const loadCurrentConfig = () => {
  try {
    const saved = localStorage.getItem(CURRENT_CONFIG_KEY)
    if (saved) {
      const config: AgentPromptOverrides = JSON.parse(saved)
      ANALYST_IDS.forEach((key) => {
        const override = config[key]
        if (override) {
          agentPrompts[key].text = override.text || ''
          agentPrompts[key].mode = override.mode || 'override'
        }
      })
      return true
    }
  } catch (error) {
    console.error('加载当前配置失败:', error)
  }
  return false
}

// 加载模板列表
const loadTemplates = () => {
  try {
    const cached = localStorage.getItem(TEMPLATES_KEY)
    if (cached) {
      promptTemplates.value = JSON.parse(cached)
    }
    const active = localStorage.getItem(ACTIVE_TEMPLATE_KEY)
    if (active) {
      activeTemplateName.value = active
    }
  } catch (error) {
    console.error('加载模板失败:', error)
  }
}

// 重置为默认提示词
const resetToDefaults = () => {
  ANALYST_IDS.forEach((key) => {
    agentPrompts[key].text = defaultPrompts.value[key] || ''
    agentPrompts[key].mode = 'override'
  })
  ElMessage.success('已恢复为默认提示词')
}

// 保存当前生效配置
const saveCurrent = () => {
  const config: AgentPromptOverrides = {}
  ANALYST_IDS.forEach((key) => {
    const text = agentPrompts[key].text.trim()
    if (text) {
      config[key] = {
        text,
        mode: agentPrompts[key].mode
      }
    }
  })
  localStorage.setItem(CURRENT_CONFIG_KEY, JSON.stringify(config))
  ElMessage.success('当前提示词已保存，将在后续分析中生效')
}

// 保存为命名模板
const saveTemplate = async () => {
  const name = newTemplateName.value.trim()
  if (!name) {
    ElMessage.warning('请输入模板名称')
    return
  }
  if (name === '默认模板') {
    ElMessage.warning('"默认模板"为系统保留名称，请使用其他名称')
    return
  }

  const config: AgentPromptOverrides = {}
  ANALYST_IDS.forEach((key) => {
    const text = agentPrompts[key].text.trim()
    if (text) {
      config[key] = {
        text,
        mode: agentPrompts[key].mode
      }
    }
  })

  if (Object.keys(config).length === 0) {
    ElMessage.warning('当前没有可保存的提示词内容')
    return
  }

  if (promptTemplates.value[name]) {
    try {
      await ElMessageBox.confirm(
        `模板"${name}"已存在，是否覆盖？`,
        '提示',
        { type: 'warning' }
      )
    } catch {
      return
    }
  }

  promptTemplates.value = { ...promptTemplates.value, [name]: config }
  localStorage.setItem(TEMPLATES_KEY, JSON.stringify(promptTemplates.value))
  newTemplateName.value = ''
  ElMessage.success('模板已保存')
}

// 应用模板
const applyTemplate = () => {
  const name = activeTemplateName.value
  if (!name) return

  if (name === '默认模板') {
    resetToDefaults()
    return
  }

  const template = promptTemplates.value[name]
  if (!template) return

  ANALYST_IDS.forEach((key) => {
    const override = template[key]
    if (override) {
      agentPrompts[key].text = override.text || ''
      agentPrompts[key].mode = override.mode || 'override'
    } else {
      agentPrompts[key].text = defaultPrompts.value[key] || ''
      agentPrompts[key].mode = 'override'
    }
  })
  ElMessage.success(`已切换模板：${name}`)
}

// 删除模板
const deleteTemplate = async () => {
  const name = activeTemplateName.value
  if (!name || name === '默认模板' || !promptTemplates.value[name]) return

  try {
    await ElMessageBox.confirm(
      `确定删除模板"${name}"？`,
      '提示',
      { type: 'warning' }
    )
  } catch {
    return
  }

  const { [name]: _, ...rest } = promptTemplates.value
  promptTemplates.value = rest
  localStorage.setItem(TEMPLATES_KEY, JSON.stringify(promptTemplates.value))

  if (activeTemplateName.value === name) {
    activeTemplateName.value = ''
    localStorage.removeItem(ACTIVE_TEMPLATE_KEY)
  }
  ElMessage.success('模板已删除')
}

// 页面初始化
onMounted(async () => {
  await fetchDefaultPrompts()
  loadTemplates()

  // 如果有当前生效配置，加载它；否则使用默认提示词
  const hasConfig = loadCurrentConfig()
  if (!hasConfig) {
    resetToDefaults()
  }
})
</script>

<style scoped lang="scss">
.agent-prompt-settings {
  padding: 24px;
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 24px;

  .header-content {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
  }

  .title-section {
    .page-title {
      font-size: 28px;
      font-weight: 700;
      color: #1a1a2e;
      margin: 0 0 8px 0;
      display: flex;
      align-items: center;
      gap: 12px;

      .title-icon {
        color: #409eff;
      }
    }

    .page-description {
      font-size: 15px;
      color: #606266;
      margin: 0;
    }
  }
}

.action-card {
  margin-bottom: 24px;

  .action-bar {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
  }

  .action-group {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .action-label {
    font-size: 14px;
    color: #606266;
    font-weight: 500;
  }
}

.prompt-editors {
  margin-bottom: 24px;

  .analyst-col {
    margin-bottom: 24px;
  }

  .analyst-card {
    height: 100%;

    :deep(.el-card__header) {
      padding: 16px 20px;
    }

    :deep(.el-card__body) {
      padding: 20px;
    }
  }

  .analyst-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .analyst-info {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .analyst-icon {
    color: #409eff;
  }

  .analyst-title {
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  .analyst-name {
    font-size: 16px;
    font-weight: 600;
    color: #1a1a2e;
  }

  .analyst-desc {
    font-size: 12px;
    color: #909399;
  }

  .prompt-editor {
    .prompt-footer {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-top: 12px;
    }

    .char-count {
      font-size: 12px;
      color: #909399;
    }
  }
}

.tips-card {
  :deep(.el-card__header) {
    padding: 12px 20px;
  }

  .tips-header {
    display: flex;
    align-items: center;
    gap: 8px;
    font-weight: 600;
    color: #1a1a2e;
  }

  .tips-content {
    ul {
      margin: 0;
      padding-left: 20px;
      color: #606266;
      font-size: 14px;
      line-height: 2;
    }

    strong {
      color: #1a1a2e;
    }
  }
}
</style>
