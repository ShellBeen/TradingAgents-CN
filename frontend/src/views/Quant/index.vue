<template>
  <div class="quant-workbench">
    <el-card class="hero-card" shadow="never">
      <div class="hero">
        <div>
          <div class="hero-title">
            <el-icon><DataAnalysis /></el-icon>
            <span>量化工作台</span>
          </div>
          <div class="hero-subtitle">
            用策略模板管理参数、运行日频回测，并查看权益曲线和交易明细。
          </div>
        </div>
        <div class="hero-actions">
          <el-button :icon="Refresh" @click="refreshAll">刷新</el-button>
          <el-button type="primary" :icon="Plus" @click="openCreateDialog">新建策略</el-button>
        </div>
      </div>
    </el-card>

    <el-alert
      class="scope-alert"
      type="warning"
      :closable="false"
      show-icon
      title="当前 MVP 仅支持 A 股、日频、单标的、long-only 回测。"
      description="这版主要用于策略研究闭环，已支持生成模拟盘建议单，但暂不包含组合回测和自动调度。"
    />

    <el-row :gutter="16" class="main-grid">
      <el-col :xs="24" :lg="10">
        <el-card class="section-card" shadow="hover">
          <template #header>
            <div class="section-header">
              <span>内置模板</span>
              <el-tag size="small" type="info">{{ templates.length }} 个</el-tag>
            </div>
          </template>

          <div class="template-grid">
            <div
              v-for="template in templates"
              :key="template.key"
              class="template-tile"
              :class="{ active: template.key === currentTemplateKey }"
              @click="useTemplate(template.key)"
            >
              <div class="template-name">{{ template.display_name }}</div>
              <div class="template-desc">{{ template.description }}</div>
              <div class="template-meta">
                <span>{{ template.market }}</span>
                <span>{{ template.frequency }}</span>
              </div>
            </div>
          </div>
        </el-card>

        <el-card class="section-card" shadow="hover">
          <template #header>
            <div class="section-header">
              <span>策略管理</span>
              <div class="section-actions">
                <el-button size="small" text :icon="Refresh" @click="loadStrategies">刷新</el-button>
                <el-button size="small" type="primary" text :icon="Plus" @click="openCreateDialog">新建</el-button>
              </div>
            </div>
          </template>

          <el-table
            :data="strategies"
            size="small"
            highlight-current-row
            max-height="420"
            @current-change="handleStrategyCurrentChange"
          >
            <el-table-column label="策略" min-width="180">
              <template #default="{ row }">
                <div class="strategy-name">{{ row.name }}</div>
                <div class="strategy-subtitle">{{ templateLabel(row.strategy_type) }}</div>
              </template>
            </el-table-column>
            <el-table-column label="状态" width="90">
              <template #default="{ row }">
                <el-tag :type="statusTagType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="更新时间" width="120">
              <template #default="{ row }">{{ formatDateShort(row.updated_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="170" fixed="right">
              <template #default="{ row }">
                <el-button size="small" type="primary" link @click.stop="editStrategy(row)">编辑</el-button>
                <el-button size="small" type="success" link @click.stop="runWithStrategy(row)">回测</el-button>
                <el-button size="small" type="danger" link @click.stop="removeStrategy(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="14">
        <el-card class="section-card" shadow="hover">
          <template #header>
            <div class="section-header">
              <span>运行回测</span>
              <el-tag size="small" type="success">{{ runModeLabel }}</el-tag>
            </div>
          </template>

          <el-form label-width="100px" class="run-form">
            <el-form-item label="运行方式">
              <el-radio-group v-model="runMode">
                <el-radio-button label="saved">已保存策略</el-radio-button>
                <el-radio-button label="template">模板临时运行</el-radio-button>
              </el-radio-group>
            </el-form-item>

            <el-form-item v-if="runMode === 'saved'" label="策略">
              <el-select v-model="runForm.strategy_id" placeholder="选择已保存策略" style="width: 100%" @change="handleStrategySelect">
                <el-option
                  v-for="strategy in activeStrategies"
                  :key="strategy.id"
                  :label="`${strategy.name} · ${templateLabel(strategy.strategy_type)}`"
                  :value="strategy.id"
                />
              </el-select>
            </el-form-item>

            <el-form-item v-else label="模板">
              <el-select v-model="runForm.strategy_type" placeholder="选择模板" style="width: 100%" @change="handleTemplateSelect">
                <el-option
                  v-for="template in templates"
                  :key="template.key"
                  :label="template.display_name"
                  :value="template.key"
                />
              </el-select>
            </el-form-item>

            <el-row :gutter="12">
              <el-col :span="10">
                <el-form-item label="股票代码">
                  <el-input v-model="runForm.symbol" placeholder="如 600519" />
                </el-form-item>
              </el-col>
              <el-col :span="14">
                <el-form-item label="回测区间">
                  <el-date-picker
                    v-model="dateRange"
                    type="daterange"
                    unlink-panels
                    start-placeholder="开始日期"
                    end-placeholder="结束日期"
                    format="YYYY-MM-DD"
                    style="width: 100%"
                  />
                </el-form-item>
              </el-col>
            </el-row>

            <el-divider content-position="left">策略参数</el-divider>
            <el-row :gutter="12">
              <el-col
                v-for="parameter in currentTemplateParameters"
                :key="parameter.name"
                :span="12"
              >
                <el-form-item :label="parameter.name">
                  <el-input-number
                    v-model="runForm.params[parameter.name]"
                    :min="parameter.min"
                    :max="parameter.max"
                    :step="parameter.type === 'int' ? 1 : 0.1"
                    :precision="parameter.type === 'int' ? 0 : 2"
                    style="width: 100%"
                  />
                  <div class="field-help">{{ parameter.description }}</div>
                </el-form-item>
              </el-col>
            </el-row>

            <el-divider content-position="left">风险假设</el-divider>
            <el-row :gutter="12">
              <el-col :span="12">
                <el-form-item label="初始资金">
                  <el-input-number v-model="runForm.risk.initial_cash" :min="1000" :step="10000" style="width: 100%" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="最大仓位">
                  <el-input-number v-model="runForm.risk.max_position" :min="0.1" :max="1" :step="0.1" :precision="2" style="width: 100%" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="佣金(bps)">
                  <el-input-number v-model="runForm.risk.commission_bps" :min="0" :step="1" :precision="2" style="width: 100%" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="滑点(bps)">
                  <el-input-number v-model="runForm.risk.slippage_bps" :min="0" :step="1" :precision="2" style="width: 100%" />
                </el-form-item>
              </el-col>
            </el-row>

            <div class="run-actions">
              <el-button type="primary" :icon="VideoPlay" @click="submitBacktest">运行回测</el-button>
              <el-button @click="resetRunForm">重置参数</el-button>
            </div>
          </el-form>
        </el-card>

        <el-card class="section-card" shadow="hover">
          <template #header>
            <div class="section-header">
              <span>回测结果</span>
              <div class="section-actions">
                <el-button
                  v-if="selectedBacktest?.id"
                  size="small"
                  type="success"
                  text
                  @click="sendToPaperTrading"
                >
                  应用到模拟盘
                </el-button>
                <el-tag v-if="selectedBacktest" size="small" type="warning">{{ selectedBacktest.symbol }}</el-tag>
              </div>
            </div>
          </template>

          <template v-if="selectedBacktest">
            <div class="result-summary">{{ selectedBacktest.summary }}</div>

            <el-row :gutter="12" class="metric-grid">
              <el-col v-for="metric in metricCards" :key="metric.label" :xs="12" :md="8">
                <div class="metric-card">
                  <div class="metric-label">{{ metric.label }}</div>
                  <div class="metric-value" :class="metric.tone">{{ metric.value }}</div>
                </div>
              </el-col>
            </el-row>

            <el-card class="chart-card" shadow="never">
              <template #header>
                <div class="chart-header">
                  <span>权益曲线</span>
                  <span class="chart-caption">策略净值 vs 标的价格</span>
                </div>
              </template>
              <div ref="equityChartRef" class="equity-chart"></div>
            </el-card>

            <el-card class="trades-card" shadow="never">
              <template #header>
                <div class="chart-header">
                  <span>交易明细</span>
                  <span class="chart-caption">{{ selectedBacktest.trades.length }} 条事件</span>
                </div>
              </template>
              <el-table :data="selectedBacktest.trades" size="small" max-height="280">
                <el-table-column prop="date" label="日期" width="120" />
                <el-table-column label="方向" width="80">
                  <template #default="{ row }">
                    <el-tag :type="row.side === 'buy' ? 'success' : 'danger'" size="small">
                      {{ row.side === 'buy' ? '买入' : '卖出' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="price" label="价格" width="90" />
                <el-table-column prop="position_before" label="前仓位" width="90" />
                <el-table-column prop="position_after" label="后仓位" width="90" />
                <el-table-column label="收益率" min-width="100">
                  <template #default="{ row }">
                    {{ row.round_trip_pnl_pct === undefined ? '-' : formatPct(row.round_trip_pnl_pct) }}
                  </template>
                </el-table-column>
                <el-table-column label="持有天数" min-width="90">
                  <template #default="{ row }">
                    {{ row.holding_days === undefined ? '-' : `${row.holding_days} 天` }}
                  </template>
                </el-table-column>
              </el-table>
            </el-card>
          </template>

          <el-empty v-else description="先运行一次回测或从列表选择结果" />
        </el-card>

        <el-card class="section-card" shadow="hover">
          <template #header>
            <div class="section-header">
              <span>最近回测</span>
              <el-button size="small" text :icon="Refresh" @click="loadBacktests">刷新</el-button>
            </div>
          </template>

          <el-table :data="backtests" size="small" max-height="280">
            <el-table-column label="时间" width="120">
              <template #default="{ row }">{{ formatDateShort(row.created_at) }}</template>
            </el-table-column>
            <el-table-column prop="symbol" label="代码" width="90" />
            <el-table-column label="策略" min-width="160">
              <template #default="{ row }">{{ row.strategy_name || templateLabel(row.strategy_type) }}</template>
            </el-table-column>
            <el-table-column label="总收益" width="100">
              <template #default="{ row }">
                <span :class="returnTone(row.metrics.total_return)">{{ formatPct(row.metrics.total_return) }}</span>
              </template>
            </el-table-column>
            <el-table-column label="最大回撤" width="100">
              <template #default="{ row }">{{ formatPct(row.metrics.max_drawdown) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="90">
              <template #default="{ row }">
                <el-button size="small" type="primary" link @click="selectBacktest(row)">查看</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>

        <el-card class="section-card" shadow="hover">
          <template #header>
            <div class="section-header">
              <span>建议单记录</span>
              <el-button size="small" text :icon="Refresh" @click="loadPaperSignals">刷新</el-button>
            </div>
          </template>

          <el-table :data="paperSignals" size="small" max-height="280">
            <el-table-column label="时间" width="120">
              <template #default="{ row }">{{ formatDateShort(row.created_at) }}</template>
            </el-table-column>
            <el-table-column prop="symbol" label="代码" width="90" />
            <el-table-column label="策略" min-width="150">
              <template #default="{ row }">{{ row.strategy_name || templateLabel(row.strategy_type || currentTemplateKey) }}</template>
            </el-table-column>
            <el-table-column label="建议" width="120">
              <template #default="{ row }">
                <el-tag :type="paperSignalActionTagType(row.action)" size="small">{{ paperSignalActionLabel(row.action) }}</el-tag>
                <span class="signal-qty">{{ row.quantity }} 股</span>
              </template>
            </el-table-column>
            <el-table-column label="状态" width="90">
              <template #default="{ row }">
                <el-tag :type="paperSignalStatusTagType(row.status)" size="small">{{ paperSignalStatusLabel(row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="150">
              <template #default="{ row }">
                <el-button size="small" type="primary" link @click="openSignalBacktest(row)">查看回测</el-button>
                <el-button
                  v-if="row.can_apply && row.status !== 'applied'"
                  size="small"
                  type="success"
                  link
                  @click="openPaperSignal(row)"
                >
                  去模拟盘
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <el-dialog v-model="strategyDialogVisible" :title="dialogTitle" width="720px">
      <el-form label-width="100px">
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="策略名称">
              <el-input v-model="strategyForm.name" maxlength="80" show-word-limit />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态">
              <el-select v-model="strategyForm.status" style="width: 100%">
                <el-option label="启用" value="active" />
                <el-option label="草稿" value="draft" />
                <el-option label="归档" value="archived" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="模板">
              <el-select v-model="strategyForm.strategy_type" style="width: 100%" @change="handleDialogTemplateChange">
                <el-option
                  v-for="template in templates"
                  :key="template.key"
                  :label="template.display_name"
                  :value="template.key"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="调仓频率">
              <el-select v-model="strategyForm.rebalance_frequency" style="width: 100%">
                <el-option label="日频" value="daily" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="描述">
          <el-input v-model="strategyForm.description" type="textarea" :rows="3" maxlength="500" show-word-limit />
        </el-form-item>

        <el-form-item label="标签">
          <el-input v-model="strategyTagInput" placeholder="用逗号分隔，例如 趋势,日频,A股" />
        </el-form-item>

        <el-divider content-position="left">策略参数</el-divider>
        <el-row :gutter="12">
          <el-col
            v-for="parameter in dialogTemplateParameters"
            :key="parameter.name"
            :span="12"
          >
            <el-form-item :label="parameter.name">
              <el-input-number
                v-model="strategyForm.params[parameter.name]"
                :min="parameter.min"
                :max="parameter.max"
                :step="parameter.type === 'int' ? 1 : 0.1"
                :precision="parameter.type === 'int' ? 0 : 2"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-divider content-position="left">风险假设</el-divider>
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="初始资金">
              <el-input-number v-model="strategyForm.risk.initial_cash" :min="1000" :step="10000" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="最大仓位">
              <el-input-number v-model="strategyForm.risk.max_position" :min="0.1" :max="1" :step="0.1" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="佣金(bps)">
              <el-input-number v-model="strategyForm.risk.commission_bps" :min="0" :step="1" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="滑点(bps)">
              <el-input-number v-model="strategyForm.risk.slippage_bps" :min="0" :step="1" :precision="2" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>

      <template #footer>
        <el-button @click="strategyDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitStrategy">{{ editingStrategyId ? '更新策略' : '创建策略' }}</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="paperPreviewVisible" title="量化建议单预览" width="560px">
      <div v-loading="paperPreviewLoading">
        <template v-if="paperPreview">
          <el-alert
            :closable="false"
            show-icon
            :type="paperPreviewAlertType"
            :title="paperPreviewTitle"
          >
            <div>{{ paperPreview.rationale }}</div>
          </el-alert>

          <el-descriptions :column="2" border style="margin-top: 16px">
            <el-descriptions-item label="标的">{{ paperPreview.symbol }}</el-descriptions-item>
            <el-descriptions-item label="策略">{{ paperPreview.strategy_name || selectedBacktest?.strategy_name || templateLabel(selectedBacktest?.strategy_type || currentTemplateKey) }}</el-descriptions-item>
            <el-descriptions-item label="信号日期">{{ paperPreview.signal_date }}</el-descriptions-item>
            <el-descriptions-item label="最新价格">{{ formatMoney(paperPreview.latest_price) }}</el-descriptions-item>
            <el-descriptions-item label="建议方向">{{ paperPreviewActionLabel }}</el-descriptions-item>
            <el-descriptions-item label="建议数量">{{ `${paperPreview.quantity} 股` }}</el-descriptions-item>
            <el-descriptions-item label="当前持仓">{{ `${paperPreview.current_quantity} 股` }}</el-descriptions-item>
            <el-descriptions-item label="目标持仓">{{ `${paperPreview.target_quantity} 股` }}</el-descriptions-item>
            <el-descriptions-item label="可用卖出">{{ `${paperPreview.available_quantity} 股` }}</el-descriptions-item>
            <el-descriptions-item label="目标仓位">{{ formatPct(paperPreview.target_position_ratio) }}</el-descriptions-item>
            <el-descriptions-item label="当前仓位">{{ formatPct(paperPreview.current_position_ratio) }}</el-descriptions-item>
            <el-descriptions-item label="预计成交额">{{ formatMoney(paperPreview.estimated_amount) }}</el-descriptions-item>
          </el-descriptions>
        </template>

        <el-empty v-else description="暂无建议单数据" />
      </div>

      <template #footer>
        <el-button @click="paperPreviewVisible = false">关闭</el-button>
        <el-button
          :loading="paperSignalSaving"
          :disabled="!paperPreview || paperPreviewSignalSaved"
          @click="savePaperSignal()"
        >
          {{ paperPreviewSaveLabel }}
        </el-button>
        <el-button
          type="primary"
          :loading="paperSignalSaving"
          :disabled="!paperPreviewActionable"
          @click="applyPaperPreview"
        >
          {{ paperPreviewActionable ? '带入模拟盘下单' : '当前无需下单' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { DataAnalysis, Plus, Refresh, VideoPlay } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { useRouter } from 'vue-router'
import {
  quantApi,
  type QuantBacktestPayload,
  type QuantBacktestResult,
  type QuantPaperPreview,
  type QuantPaperSignal,
  type QuantPaperSignalStatus,
  type QuantStrategy,
  type QuantStrategyPayload,
  type QuantTemplate,
  type QuantTemplateParameter,
  type StrategyRiskSettings,
  type StrategyStatus,
  type StrategyType
} from '@/api/quant'

interface StrategyFormState {
  name: string
  description: string
  strategy_type: StrategyType
  market: string
  rebalance_frequency: string
  params: Record<string, number>
  risk: StrategyRiskSettings
  status: StrategyStatus
}

interface RunFormState {
  strategy_id?: string
  strategy_type?: StrategyType
  symbol: string
  market: string
  params: Record<string, number>
  risk: StrategyRiskSettings
}

interface MetricCard {
  label: string
  value: string
  tone: string
}

const templates = ref<QuantTemplate[]>([])
const strategies = ref<QuantStrategy[]>([])
const backtests = ref<QuantBacktestResult[]>([])
const paperSignals = ref<QuantPaperSignal[]>([])
const selectedStrategyId = ref<string>('')
const selectedBacktest = ref<QuantBacktestResult | null>(null)
const currentTemplateKey = ref<StrategyType>('ma_cross')

const strategyDialogVisible = ref(false)
const editingStrategyId = ref<string>('')
const strategyTagInput = ref('')
const paperPreviewVisible = ref(false)
const paperPreviewLoading = ref(false)
const paperSignalSaving = ref(false)
const paperPreview = ref<QuantPaperPreview | null>(null)
const paperPreviewSignal = ref<QuantPaperSignal | null>(null)

const runMode = ref<'saved' | 'template'>('template')
const dateRange = ref<[Date, Date] | null>(defaultDateRange())

const strategyForm = ref<StrategyFormState>(createEmptyStrategyForm('ma_cross'))
const runForm = ref<RunFormState>(createRunForm('ma_cross'))
const router = useRouter()

const equityChartRef = ref<HTMLElement | null>(null)
let equityChart: echarts.ECharts | null = null

function cloneDeep<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T
}

function defaultRiskSettings(): StrategyRiskSettings {
  return {
    initial_cash: 100000,
    commission_bps: 5,
    slippage_bps: 5,
    max_position: 1
  }
}

function defaultDateRange(): [Date, Date] {
  const end = new Date()
  const start = new Date()
  start.setMonth(start.getMonth() - 12)
  return [start, end]
}

function createEmptyStrategyForm(strategyType: StrategyType): StrategyFormState {
  const template = findTemplate(strategyType)
  return {
    name: '',
    description: '',
    strategy_type: strategyType,
    market: template?.market || 'CN',
    rebalance_frequency: template?.frequency || 'daily',
    params: cloneDeep(template?.defaults || {}),
    risk: defaultRiskSettings(),
    status: 'active'
  }
}

function createRunForm(strategyType: StrategyType): RunFormState {
  const template = findTemplate(strategyType)
  return {
    strategy_type: strategyType,
    symbol: '',
    market: template?.market || 'CN',
    params: cloneDeep(template?.defaults || {}),
    risk: defaultRiskSettings()
  }
}

function findTemplate(strategyType: StrategyType): QuantTemplate | undefined {
  return templates.value.find((item) => item.key === strategyType)
}

const activeStrategies = computed(() => strategies.value.filter((item) => item.status !== 'archived'))

const runModeLabel = computed(() => (runMode.value === 'saved' ? '按已保存策略运行' : '按模板临时运行'))

const currentTemplate = computed<QuantTemplate | undefined>(() => {
  if (runMode.value === 'saved') {
    const strategy = strategies.value.find((item) => item.id === runForm.value.strategy_id)
    return strategy ? findTemplate(strategy.strategy_type) : undefined
  }
  if (!runForm.value.strategy_type) {
    return undefined
  }
  return findTemplate(runForm.value.strategy_type)
})

const currentTemplateParameters = computed<QuantTemplateParameter[]>(() => currentTemplate.value?.parameters || [])

const dialogTemplate = computed<QuantTemplate | undefined>(() => findTemplate(strategyForm.value.strategy_type))
const dialogTemplateParameters = computed<QuantTemplateParameter[]>(() => dialogTemplate.value?.parameters || [])

const dialogTitle = computed(() => (editingStrategyId.value ? '编辑量化策略' : '新建量化策略'))
const paperPreviewActionable = computed(() => {
  return Boolean(paperPreview.value?.can_apply && paperPreview.value.action !== 'hold' && paperPreview.value.quantity > 0)
})
const paperPreviewActionLabel = computed(() => {
  if (!paperPreview.value) return '-'
  if (paperPreview.value.action === 'buy') return '买入 / 加仓'
  if (paperPreview.value.action === 'sell') return '卖出 / 减仓'
  return '观望'
})
const paperPreviewTitle = computed(() => {
  if (!paperPreview.value) return '建议单预览'
  if (paperPreview.value.action === 'buy') return '当前信号建议买入'
  if (paperPreview.value.action === 'sell') return '当前信号建议卖出'
  return '当前信号无需调仓'
})
const paperPreviewAlertType = computed<'success' | 'warning' | 'info'>(() => {
  if (!paperPreview.value) return 'info'
  if (paperPreview.value.action === 'buy') return 'success'
  if (paperPreview.value.action === 'sell') return 'warning'
  return 'info'
})
const paperPreviewSignalSaved = computed(() => Boolean(paperPreviewSignal.value?.id))
const paperPreviewSaveLabel = computed(() => {
  if (paperPreviewSignal.value?.id) {
    return paperPreviewActionable.value ? '建议单已保存' : '快照已保存'
  }
  return paperPreviewActionable.value ? '保存建议单' : '保存快照'
})

const metricCards = computed<MetricCard[]>(() => {
  if (!selectedBacktest.value) {
    return []
  }
  const metrics = selectedBacktest.value.metrics
  return [
    { label: '总收益', value: formatPct(metrics.total_return), tone: toneFromNumber(metrics.total_return) },
    { label: '年化收益', value: formatPct(metrics.annualized_return), tone: toneFromNumber(metrics.annualized_return) },
    { label: '最大回撤', value: formatPct(metrics.max_drawdown), tone: toneFromNumber(metrics.max_drawdown) },
    { label: '夏普比率', value: formatFixed(metrics.sharpe_ratio), tone: 'neutral' },
    { label: '最终权益', value: formatMoney(metrics.final_equity), tone: 'neutral' },
    { label: '胜率', value: metrics.win_rate == null ? '-' : formatPct(metrics.win_rate), tone: 'neutral' },
    { label: '交易次数', value: String(metrics.trade_count), tone: 'neutral' },
    { label: '相对买入持有', value: formatPct(metrics.alpha_vs_buy_hold), tone: toneFromNumber(metrics.alpha_vs_buy_hold) },
    { label: '暴露比例', value: formatPct(metrics.exposure_ratio), tone: 'neutral' }
  ]
})

function formatDateShort(value?: string): string {
  if (!value) return '-'
  return new Date(value).toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

function formatMoney(value: number): string {
  return Number(value || 0).toLocaleString('zh-CN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  })
}

function formatFixed(value: number): string {
  return Number(value || 0).toFixed(2)
}

function formatPct(value: number): string {
  return `${(Number(value || 0) * 100).toFixed(2)}%`
}

function toneFromNumber(value: number): string {
  if (value > 0) return 'positive'
  if (value < 0) return 'negative'
  return 'neutral'
}

function returnTone(value: number): string {
  return toneFromNumber(value)
}

function statusLabel(status: StrategyStatus): string {
  if (status === 'active') return '启用'
  if (status === 'draft') return '草稿'
  return '归档'
}

function statusTagType(status: StrategyStatus): 'success' | 'warning' | 'info' {
  if (status === 'active') return 'success'
  if (status === 'draft') return 'warning'
  return 'info'
}

function templateLabel(strategyType: StrategyType): string {
  return findTemplate(strategyType)?.display_name || strategyType
}

function normalizeSymbol(symbol: string): string {
  return symbol.trim().toUpperCase()
}

function formatDateForApi(date: Date): string {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function syncRunFormWithTemplate(strategyType: StrategyType): void {
  const template = findTemplate(strategyType)
  if (!template) return
  currentTemplateKey.value = strategyType
  runForm.value.strategy_type = strategyType
  runForm.value.market = template.market
  runForm.value.params = cloneDeep(template.defaults)
  runForm.value.risk = defaultRiskSettings()
}

function syncRunFormWithStrategy(strategy: QuantStrategy): void {
  selectedStrategyId.value = strategy.id
  runForm.value.strategy_id = strategy.id
  runForm.value.strategy_type = undefined
  runForm.value.market = strategy.market
  runForm.value.params = cloneDeep(strategy.params)
  runForm.value.risk = cloneDeep(strategy.risk)
  currentTemplateKey.value = strategy.strategy_type
}

async function loadTemplates(): Promise<void> {
  const res = await quantApi.listTemplates()
  if (res.success) {
    templates.value = res.data
    if (!findTemplate(currentTemplateKey.value) && templates.value[0]) {
      currentTemplateKey.value = templates.value[0].key
    }
    if (!editingStrategyId.value) {
      strategyForm.value = createEmptyStrategyForm(currentTemplateKey.value)
    }
    if (runMode.value === 'template') {
      syncRunFormWithTemplate(currentTemplateKey.value)
    }
  }
}

async function loadStrategies(): Promise<void> {
  const res = await quantApi.listStrategies()
  if (res.success) {
    strategies.value = res.data
    if (selectedStrategyId.value) {
      const selected = strategies.value.find((item) => item.id === selectedStrategyId.value)
      if (!selected) {
        selectedStrategyId.value = ''
      }
    }
  }
}

async function loadBacktests(): Promise<void> {
  const res = await quantApi.listBacktests(20)
  if (res.success) {
    backtests.value = res.data
    if (!selectedBacktest.value && backtests.value[0]) {
      selectedBacktest.value = backtests.value[0]
    }
  }
}

async function loadPaperSignals(): Promise<void> {
  const res = await quantApi.listPaperSignals(20)
  if (res.success) {
    paperSignals.value = res.data
  }
}

async function refreshAll(): Promise<void> {
  await Promise.all([loadTemplates(), loadStrategies(), loadBacktests(), loadPaperSignals()])
}

function useTemplate(strategyType: StrategyType): void {
  currentTemplateKey.value = strategyType
  runMode.value = 'template'
  runForm.value = createRunForm(strategyType)
}

function openCreateDialog(): void {
  editingStrategyId.value = ''
  strategyTagInput.value = ''
  strategyForm.value = createEmptyStrategyForm(currentTemplateKey.value)
  strategyDialogVisible.value = true
}

function editStrategy(strategy: QuantStrategy): void {
  editingStrategyId.value = strategy.id
  strategyTagInput.value = strategy.tags.join(', ')
  strategyForm.value = {
    name: strategy.name,
    description: strategy.description || '',
    strategy_type: strategy.strategy_type,
    market: strategy.market,
    rebalance_frequency: strategy.rebalance_frequency,
    params: cloneDeep(strategy.params),
    risk: cloneDeep(strategy.risk),
    status: strategy.status
  }
  strategyDialogVisible.value = true
}

async function removeStrategy(strategy: QuantStrategy): Promise<void> {
  await ElMessageBox.confirm(`确定删除策略“${strategy.name}”吗？`, '删除策略', {
    type: 'warning'
  })
  const res = await quantApi.deleteStrategy(strategy.id)
  if (res.success) {
    ElMessage.success('策略已删除')
    if (selectedStrategyId.value === strategy.id) {
      selectedStrategyId.value = ''
      runMode.value = 'template'
      syncRunFormWithTemplate(currentTemplateKey.value)
    }
    await loadStrategies()
  }
}

function handleDialogTemplateChange(value: StrategyType): void {
  const template = findTemplate(value)
  if (!template) return
  strategyForm.value.strategy_type = value
  strategyForm.value.market = template.market
  strategyForm.value.rebalance_frequency = template.frequency
  strategyForm.value.params = cloneDeep(template.defaults)
}

async function submitStrategy(): Promise<void> {
  if (!strategyForm.value.name.trim()) {
    ElMessage.warning('请输入策略名称')
    return
  }

  const payload: QuantStrategyPayload = {
    name: strategyForm.value.name.trim(),
    description: strategyForm.value.description.trim() || undefined,
    strategy_type: strategyForm.value.strategy_type,
    market: strategyForm.value.market,
    rebalance_frequency: strategyForm.value.rebalance_frequency,
    params: cloneDeep(strategyForm.value.params),
    risk: cloneDeep(strategyForm.value.risk),
    status: strategyForm.value.status,
    tags: strategyTagInput.value.split(',').map((item) => item.trim()).filter(Boolean)
  }

  if (editingStrategyId.value) {
    const res = await quantApi.updateStrategy(editingStrategyId.value, payload)
    if (res.success) {
      ElMessage.success('策略更新成功')
    }
  } else {
    const res = await quantApi.createStrategy(payload)
    if (res.success) {
      ElMessage.success('策略创建成功')
    }
  }

  strategyDialogVisible.value = false
  await loadStrategies()
}

function handleStrategyCurrentChange(strategy?: QuantStrategy): void {
  if (!strategy) return
  selectedStrategyId.value = strategy.id
}

function runWithStrategy(strategy: QuantStrategy): void {
  runMode.value = 'saved'
  syncRunFormWithStrategy(strategy)
}

function handleStrategySelect(strategyId: string): void {
  const strategy = strategies.value.find((item) => item.id === strategyId)
  if (!strategy) return
  syncRunFormWithStrategy(strategy)
}

function handleTemplateSelect(strategyType: StrategyType): void {
  syncRunFormWithTemplate(strategyType)
}

function resetRunForm(): void {
  if (runMode.value === 'saved') {
    const strategy = strategies.value.find((item) => item.id === runForm.value.strategy_id)
    if (strategy) {
      syncRunFormWithStrategy(strategy)
      return
    }
  }
  syncRunFormWithTemplate(currentTemplateKey.value)
}

async function submitBacktest(): Promise<void> {
  if (!dateRange.value) {
    ElMessage.warning('请选择回测区间')
    return
  }

  const symbol = normalizeSymbol(runForm.value.symbol)
  if (!symbol) {
    ElMessage.warning('请输入股票代码')
    return
  }

  const payload: QuantBacktestPayload = {
    symbol,
    market: runForm.value.market,
    start_date: formatDateForApi(dateRange.value[0]),
    end_date: formatDateForApi(dateRange.value[1]),
    params: cloneDeep(runForm.value.params),
    risk: cloneDeep(runForm.value.risk),
    save_result: true
  }

  if (runMode.value === 'saved') {
    if (!runForm.value.strategy_id) {
      ElMessage.warning('请选择已保存策略')
      return
    }
    payload.strategy_id = runForm.value.strategy_id
  } else {
    if (!runForm.value.strategy_type) {
      ElMessage.warning('请选择模板')
      return
    }
    payload.strategy_type = runForm.value.strategy_type
  }

  const res = await quantApi.runBacktest(payload)
  if (res.success) {
    selectedBacktest.value = res.data
    ElMessage.success('回测执行完成')
    await loadBacktests()
  }
}

function selectBacktest(backtest: QuantBacktestResult): void {
  selectedBacktest.value = backtest
}

async function sendToPaperTrading(): Promise<void> {
  if (!selectedBacktest.value?.id) {
    ElMessage.warning('当前回测结果尚未保存，无法生成建议单')
    return
  }

  paperPreviewLoading.value = true
  paperPreview.value = null
  paperPreviewSignal.value = null

  try {
    const res = await quantApi.getPaperPreview(selectedBacktest.value.id)
    if (!res.success) {
      ElMessage.error(res.message || '生成建议单失败')
      return
    }

    paperPreview.value = res.data
    paperPreviewVisible.value = true
  } catch (error: any) {
    ElMessage.error(error?.message || '生成建议单失败')
  } finally {
    paperPreviewLoading.value = false
  }
}

async function savePaperSignal(silent = false): Promise<QuantPaperSignal | null> {
  if (paperPreviewSignal.value?.id) {
    return paperPreviewSignal.value
  }
  if (!paperPreview.value?.backtest_id) {
    ElMessage.warning('当前回测结果尚未保存')
    return null
  }

  paperSignalSaving.value = true
  try {
    const res = await quantApi.createPaperSignal(paperPreview.value.backtest_id)
    if (!res.success) {
      ElMessage.error(res.message || '保存建议单失败')
      return null
    }

    paperPreviewSignal.value = res.data
    await loadPaperSignals()
    if (!silent) {
      ElMessage.success(res.message || '建议单已保存')
    }
    return res.data
  } catch (error: any) {
    ElMessage.error(error?.message || '保存建议单失败')
    return null
  } finally {
    paperSignalSaving.value = false
  }
}

function pushPaperOrderQuery(preview: QuantPaperPreview, signalId = ''): void {
  router.push({
    name: 'PaperTradingHome',
    query: {
      code: preview.symbol,
      market: preview.market,
      side: preview.action,
      qty: String(preview.quantity),
      strategy_id: preview.strategy_id || '',
      strategy_name: preview.strategy_name || '',
      backtest_id: preview.backtest_id,
      source_type: preview.source_type,
      signal_id: signalId,
      signal: String(preview.signal),
      signal_date: preview.signal_date,
      latest_price: String(preview.latest_price),
      rationale: preview.rationale,
      target_quantity: String(preview.target_quantity),
      current_quantity: String(preview.current_quantity),
      available_quantity: String(preview.available_quantity),
      estimated_amount: String(preview.estimated_amount),
      target_position_ratio: String(preview.target_position_ratio),
      current_position_ratio: String(preview.current_position_ratio)
    }
  })
}

async function applyPaperPreview(): Promise<void> {
  if (!paperPreview.value) {
    ElMessage.warning('建议单尚未生成')
    return
  }

  const preview = paperPreview.value
  if (!preview.can_apply || preview.action === 'hold' || preview.quantity <= 0) {
    ElMessage.info(preview.rationale || '当前无需调仓')
    return
  }

  const savedSignal = await savePaperSignal(true)
  if (!savedSignal) {
    return
  }

  paperPreviewVisible.value = false
  pushPaperOrderQuery(preview, savedSignal.id)
}

function paperSignalActionLabel(action: QuantPaperPreview['action']): string {
  if (action === 'buy') return '买入'
  if (action === 'sell') return '卖出'
  return '观望'
}

function paperSignalActionTagType(action: QuantPaperPreview['action']): 'success' | 'danger' | 'info' {
  if (action === 'buy') return 'success'
  if (action === 'sell') return 'danger'
  return 'info'
}

function paperSignalStatusLabel(status: QuantPaperSignalStatus): string {
  if (status === 'pending') return '待执行'
  if (status === 'applied') return '已执行'
  return '无需执行'
}

function paperSignalStatusTagType(status: QuantPaperSignalStatus): 'warning' | 'success' | 'info' {
  if (status === 'pending') return 'warning'
  if (status === 'applied') return 'success'
  return 'info'
}

async function openSignalBacktest(signal: QuantPaperSignal): Promise<void> {
  const cached = backtests.value.find((item) => item.id === signal.backtest_id)
  if (cached) {
    selectedBacktest.value = cached
    return
  }

  const res = await quantApi.getBacktest(signal.backtest_id)
  if (res.success) {
    selectedBacktest.value = res.data
  }
}

function openPaperSignal(signal: QuantPaperSignal): void {
  pushPaperOrderQuery(signal, signal.id)
}

function renderEquityChart(): void {
  if (!equityChartRef.value || !selectedBacktest.value) return

  if (!equityChart) {
    equityChart = echarts.init(equityChartRef.value)
  }

  const curve = selectedBacktest.value.equity_curve
  const dates = curve.map((item) => item.date)
  const equity = curve.map((item) => item.equity)
  const close = curve.map((item) => item.close)
  const drawdown = curve.map((item) => Number((item.drawdown * 100).toFixed(2)))

  equityChart.setOption({
    animation: false,
    tooltip: {
      trigger: 'axis'
    },
    legend: {
      data: ['策略权益', '收盘价', '回撤%']
    },
    grid: [
      { left: 48, right: 20, top: 44, height: '52%' },
      { left: 48, right: 20, top: '72%', height: '18%' }
    ],
    xAxis: [
      {
        type: 'category',
        data: dates,
        boundaryGap: false
      },
      {
        type: 'category',
        data: dates,
        boundaryGap: false,
        gridIndex: 1,
        axisLabel: { show: false }
      }
    ],
    yAxis: [
      {
        type: 'value',
        scale: true
      },
      {
        type: 'value',
        scale: true,
        gridIndex: 1
      }
    ],
    series: [
      {
        name: '策略权益',
        type: 'line',
        smooth: true,
        showSymbol: false,
        lineStyle: { width: 2, color: '#0f766e' },
        areaStyle: { color: 'rgba(15, 118, 110, 0.08)' },
        data: equity
      },
      {
        name: '收盘价',
        type: 'line',
        smooth: true,
        showSymbol: false,
        lineStyle: { width: 2, color: '#c2410c' },
        data: close
      },
      {
        name: '回撤%',
        type: 'bar',
        xAxisIndex: 1,
        yAxisIndex: 1,
        itemStyle: { color: '#ef4444' },
        data: drawdown
      }
    ]
  })
}

function handleResize(): void {
  equityChart?.resize()
}

watch(
  () => selectedBacktest.value,
  async () => {
    await nextTick()
    renderEquityChart()
  },
  { deep: true }
)

watch(runMode, (mode) => {
  if (mode === 'saved') {
    const fallbackStrategy = strategies.value.find((item) => item.id === selectedStrategyId.value) || activeStrategies.value[0]
    if (fallbackStrategy) {
      syncRunFormWithStrategy(fallbackStrategy)
    }
    return
  }
  syncRunFormWithTemplate(currentTemplateKey.value)
})

onMounted(async () => {
  await refreshAll()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  equityChart?.dispose()
  equityChart = null
})
</script>

<style lang="scss" scoped>
.quant-workbench {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.hero-card,
.section-card {
  border-radius: 20px;
}

.hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 8px 4px;
}

.hero-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 24px;
  font-weight: 700;
  color: #0f172a;
}

.hero-subtitle {
  margin-top: 8px;
  color: #475569;
  font-size: 14px;
}

.hero-actions {
  display: flex;
  gap: 12px;
}

.scope-alert {
  border-radius: 16px;
}

.main-grid {
  margin-bottom: 8px;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-weight: 600;
}

.section-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.template-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 12px;
}

.template-tile {
  padding: 14px;
  border: 1px solid #dbe4ee;
  border-radius: 16px;
  cursor: pointer;
  transition: all 0.2s ease;
  background: linear-gradient(180deg, #ffffff 0%, #f8fbff 100%);
}

.template-tile:hover,
.template-tile.active {
  border-color: #0f766e;
  box-shadow: 0 8px 24px rgba(15, 118, 110, 0.12);
  transform: translateY(-1px);
}

.template-name {
  font-weight: 700;
  color: #0f172a;
}

.template-desc {
  margin-top: 8px;
  color: #64748b;
  font-size: 13px;
  line-height: 1.6;
  min-height: 42px;
}

.template-meta {
  display: flex;
  justify-content: space-between;
  margin-top: 10px;
  color: #0f766e;
  font-size: 12px;
  font-weight: 600;
}

.strategy-name {
  font-weight: 600;
  color: #0f172a;
}

.strategy-subtitle {
  margin-top: 4px;
  color: #64748b;
  font-size: 12px;
}

.run-form :deep(.el-form-item) {
  margin-bottom: 16px;
}

.field-help {
  font-size: 12px;
  color: #64748b;
  line-height: 1.5;
  margin-top: 6px;
}

.run-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
}

.result-summary {
  margin-bottom: 16px;
  padding: 14px 16px;
  border-radius: 16px;
  background: linear-gradient(135deg, #eff6ff 0%, #ecfeff 100%);
  color: #0f172a;
  line-height: 1.7;
}

.metric-grid {
  margin-bottom: 12px;
}

.metric-card {
  height: 100%;
  padding: 14px;
  border-radius: 16px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
}

.metric-label {
  color: #64748b;
  font-size: 12px;
}

.metric-value {
  margin-top: 10px;
  font-size: 20px;
  font-weight: 700;
  color: #0f172a;
}

.metric-value.positive,
.positive {
  color: #15803d;
}

.metric-value.negative,
.negative {
  color: #dc2626;
}

.metric-value.neutral,
.neutral {
  color: #0f172a;
}

.chart-card,
.trades-card {
  margin-top: 16px;
  border-radius: 16px;
}

.chart-header {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
}

.chart-caption {
  color: #64748b;
  font-size: 12px;
}

.signal-qty {
  margin-left: 8px;
  color: #475569;
  font-size: 12px;
}

.equity-chart {
  height: 360px;
}

@media (max-width: 992px) {
  .hero {
    flex-direction: column;
    align-items: flex-start;
  }

  .hero-actions,
  .run-actions {
    width: 100%;
    justify-content: flex-start;
    flex-wrap: wrap;
  }
}
</style>
