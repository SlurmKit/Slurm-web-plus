<!-- SPDX-License-Identifier: MIT -->
<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import {
  useGatewayAPI,
  type SlurmManagementOperation,
  type SlurmOperationField
} from '@/composables/GatewayAPI'
import { useRuntimeStore } from '@/stores/runtime'
import { t } from '@/locales'
import OperationField from './OperationField.vue'

const props = defineProps<{ cluster: string }>()
const gateway = useGatewayAPI()
const runtime = useRuntimeStore()
const operations = ref<SlurmManagementOperation[]>([])
const loaded = ref(false)
const busy = ref(false)
const error = ref('')
const filter = ref('')
const version = ref('')
const selected = ref<SlurmManagementOperation>()
const parameters = ref<Record<string, string | number>>({})
const queryValues = ref<Record<string, string | number>>({})
const bodyValues = ref<Record<string, string | number>>({})
const raw = ref(false)
const query = ref('')
const body = ref('')
const result = ref<{ status: number; data: unknown }>()
const confirmed = ref(false)

const apiVersion = (operation: SlurmManagementOperation) => operation.path.split('/')[2] ?? ''
const versions = computed(() =>
  [...new Set(operations.value.map(apiVersion))].sort((a, b) =>
    b.localeCompare(a, undefined, { numeric: true })
  )
)
const available = computed(() =>
  operations.value.filter(
    (operation) =>
      (!version.value || apiVersion(operation) === version.value) &&
      `${operation.method} ${operation.path} ${operation.summary}`
        .toLowerCase()
        .includes(filter.value.trim().toLowerCase())
  )
)
const pathParameters = computed(() =>
  [...(selected.value?.path.matchAll(/\{([^}]+)\}/g) || [])].map((part) => {
    const name = part[1]!
    return (
      selected.value?.parameters.find(
        (field) => field.location === 'path' && field.name === name
      ) ?? { name, type: 'string', required: true, description: '', enum: [] }
    )
  })
)
const queryFields = computed(
  () => selected.value?.parameters.filter((field) => field.location === 'query') ?? []
)
const bodyFields = computed(() => selected.value?.body?.fields ?? [])
const resultFailed = computed(() => {
  const response = result.value
  return (
    response !== undefined &&
    (response.status >= 400 ||
      (typeof response.data === 'object' &&
        response.data !== null &&
        'errors' in response.data &&
        Array.isArray(response.data.errors) &&
        response.data.errors.length > 0))
  )
})
watch(
  [parameters, queryValues, bodyValues, raw, query, body],
  () => {
    confirmed.value = false
  },
  { deep: true }
)
watch([selected, version], () => {
  parameters.value = {}
  queryValues.value = {}
  bodyValues.value = {}
  query.value = ''
  body.value = ''
  confirmed.value = false
  raw.value = false
  result.value = undefined
  error.value = ''
})

async function load() {
  if (loaded.value || busy.value) return
  busy.value = true
  error.value = ''
  try {
    operations.value = await gateway.managementOperations(props.cluster)
    version.value = versions.value[0] ?? ''
    loaded.value = true
  } catch (reason) {
    error.value = reason instanceof Error ? reason.message : t('Unable to read Slurm operations')
  } finally {
    busy.value = false
  }
}

function fieldValues(fields: SlurmOperationField[], values: Record<string, string | number>) {
  const data: Record<string, unknown> = {}
  for (const field of fields) {
    const value = String(values[field.name] ?? '').trim()
    if (!value) {
      if (field.required) throw new Error(t('Enter {name}', { name: field.name }))
      continue
    }
    data[field.name] = field.type === 'string' ? values[field.name] : JSON.parse(value)
  }
  return data
}

async function submit() {
  const operation = selected.value
  if (!operation || !confirmed.value || busy.value) return
  error.value = ''
  result.value = undefined
  busy.value = true
  confirmed.value = false
  try {
    const payload: Record<string, unknown> = {
      method: operation.method,
      path: operation.path,
      params: Object.fromEntries(
        Object.entries(parameters.value).map(([key, value]) => [key, String(value)])
      ),
      query: raw.value
        ? query.value.trim()
          ? JSON.parse(query.value)
          : {}
        : fieldValues(queryFields.value, queryValues.value)
    }
    if (raw.value || (operation.body && !bodyFields.value.length)) {
      if (body.value.trim()) payload.body = JSON.parse(body.value)
      else if (operation.body?.required)
        throw new Error(t('Enter {name}', { name: t('Request body (JSON)') }))
    } else if (operation.body) {
      const data = fieldValues(bodyFields.value, bodyValues.value)
      if (Object.keys(data).length || operation.body.required) payload.body = data
    }
    result.value = await gateway.managementRequest(props.cluster, payload)
  } catch (reason) {
    error.value = reason instanceof Error ? reason.message : t('Slurm request failed')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <details
    v-if="runtime.hasClusterPermission(cluster, 'slurm-api-manage')"
    class="rounded-lg border border-gray-200 px-4 py-3 text-sm text-gray-800 dark:border-gray-700 dark:text-gray-100"
    @toggle="($event.currentTarget as HTMLDetailsElement).open && load()"
  >
    <summary class="cursor-pointer font-semibold">{{ t('Advanced Slurm operations') }}</summary>
    <form class="mt-3 space-y-3" @submit.prevent="submit">
      <p v-if="busy && !loaded" role="status">{{ t('Loading available operations…') }}</p>
      <button v-if="error && !loaded" type="button" class="underline" @click="load">
        {{ t('Retry') }}
      </button>
      <fieldset v-if="loaded" :disabled="busy" class="space-y-3">
        <div class="grid gap-3 sm:grid-cols-2">
          <label>
            {{ t('API version') }}
            <select
              v-model="version"
              class="mt-1 block w-full rounded-md dark:bg-gray-800"
              @change="selected = undefined"
            >
              <option value="">{{ t('All versions') }}</option>
              <option v-for="item in versions" :key="item" :value="item">{{ item }}</option>
            </select>
          </label>
          <label>
            {{ t('Search operations') }}
            <input
              v-model="filter"
              type="search"
              class="mt-1 block w-full rounded-md dark:bg-gray-800"
            />
          </label>
        </div>
        <label class="block">
          {{ t('Operation') }}
          <select v-model="selected" class="mt-1 block w-full rounded-md dark:bg-gray-800">
            <option :value="undefined">
              {{ t('Choose an operation ({count})', { count: available.length }) }}
            </option>
            <option
              v-for="operation in available"
              :key="`${operation.method} ${operation.path}`"
              :value="operation"
            >
              {{ operation.summary ? `${operation.summary} · ` : '' }}{{ operation.method }}
              {{ operation.path }}
            </option>
          </select>
        </label>
        <template v-if="selected">
          <OperationField
            v-for="field in pathParameters"
            :key="field.name"
            v-model="parameters[field.name]"
            :field="field"
            path
          />
          <details
            v-if="queryFields.length && !raw"
            class="space-y-2 rounded-md border border-gray-200 p-3 dark:border-gray-700"
            :open="queryFields.some((field) => field.required)"
          >
            <summary class="cursor-pointer">{{ t('Query parameters') }}</summary>
            <OperationField
              v-for="field in queryFields"
              :key="field.name"
              v-model="queryValues[field.name]"
              :field="field"
            />
          </details>
          <div v-if="bodyFields.length && !raw" class="space-y-2">
            <p class="font-semibold">{{ t('Request fields') }}</p>
            <OperationField
              v-for="field in bodyFields"
              :key="field.name"
              v-model="bodyValues[field.name]"
              :field="field"
            />
          </div>
          <label class="flex items-center gap-2"
            ><input v-model="raw" type="checkbox" class="rounded" /> {{ t('Raw JSON') }}</label
          >
          <label v-if="raw" class="block">
            {{ t('Query parameters (JSON)') }}
            <textarea
              v-model="query"
              class="mt-1 block w-full rounded-md font-mono dark:bg-gray-800"
              rows="2"
              placeholder="{}"
            />
          </label>
          <label
            v-if="
              (selected.body && !bodyFields.length) ||
              (raw && !['GET', 'HEAD', 'OPTIONS'].includes(selected.method))
            "
            class="block"
          >
            {{ t('Request body (JSON)') }}
            <textarea
              v-model="body"
              class="mt-1 block w-full rounded-md font-mono dark:bg-gray-800"
              rows="5"
              placeholder="{}"
            />
          </label>
          <label class="flex items-center gap-2"
            ><input v-model="confirmed" type="checkbox" class="rounded" />
            {{ t('Run this operation with the cluster Agent credential') }}</label
          >
          <button
            :disabled="!confirmed"
            type="submit"
            class="bg-slurmweb-dark rounded-md px-3 py-2 font-semibold text-white disabled:opacity-50"
          >
            {{ t('Run operation') }}
          </button>
        </template>
      </fieldset>
      <p v-if="error" role="alert" class="text-red-700 dark:text-red-300">{{ error }}</p>
      <div v-if="result" aria-live="polite">
        <p :class="{ 'text-red-700 dark:text-red-300': resultFailed }">
          {{
            result.status >= 400
              ? t('Request failed (HTTP {status})', { status: result.status })
              : `HTTP ${result.status}`
          }}
          <span v-if="resultFailed && result.status < 400">
            · {{ t('Slurm reported errors') }}</span
          >
        </p>
        <pre class="mt-2 max-h-80 overflow-auto rounded-md bg-gray-100 p-3 dark:bg-gray-800">{{
          JSON.stringify(result.data, null, 2)
        }}</pre>
      </div>
    </form>
  </details>
</template>
