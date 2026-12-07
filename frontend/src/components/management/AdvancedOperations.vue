<!-- SPDX-License-Identifier: MIT -->

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useGatewayAPI, type SlurmManagementOperation } from '@/composables/GatewayAPI'
import { useRuntimeStore } from '@/stores/runtime'

const props = defineProps<{ cluster: string }>()
const gateway = useGatewayAPI()
const runtime = useRuntimeStore()
const operations = ref<SlurmManagementOperation[]>([])
const loaded = ref(false)
const busy = ref(false)
const error = ref('')
const filter = ref('')
const selected = ref<SlurmManagementOperation>()
const parameters = ref<Record<string, string>>({})
const query = ref('')
const body = ref('')
const result = ref<{ status: number; data: unknown }>()
const confirmed = ref(false)
const available = computed(() =>
  operations.value.filter((operation) =>
    `${operation.method} ${operation.path} ${operation.summary}`
      .toLowerCase()
      .includes(filter.value.trim().toLowerCase())
  )
)
const pathParameters = computed(() =>
  [...(selected.value?.path.matchAll(/\{([^}]+)\}/g) || [])].map((part) => part[1]!)
)
const canSendBody = computed(
  () => selected.value && !['GET', 'HEAD', 'OPTIONS'].includes(selected.value.method)
)
watch(
  [selected, parameters, query, body],
  () => {
    confirmed.value = false
  },
  { deep: true }
)

async function load(event: Event) {
  if (!(event.currentTarget as HTMLDetailsElement).open || loaded.value || busy.value) return
  busy.value = true
  error.value = ''
  try {
    operations.value = await gateway.managementOperations(props.cluster)
    loaded.value = true
  } catch (reason) {
    error.value = reason instanceof Error ? reason.message : 'Unable to read Slurm operations'
  } finally {
    busy.value = false
  }
}

function select() {
  parameters.value = {}
  query.value = ''
  body.value = ''
  result.value = undefined
  error.value = ''
}

async function submit() {
  if (!selected.value || !confirmed.value || busy.value) return
  error.value = ''
  result.value = undefined
  busy.value = true
  confirmed.value = false
  try {
    const payload: Record<string, unknown> = {
      method: selected.value.method,
      path: selected.value.path,
      params: parameters.value,
      query: query.value.trim() ? JSON.parse(query.value) : {}
    }
    if (canSendBody.value && body.value.trim()) payload.body = JSON.parse(body.value)
    result.value = await gateway.managementRequest(props.cluster, payload)
  } catch (reason) {
    error.value = reason instanceof Error ? reason.message : 'Slurm request failed'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <details
    v-if="runtime.hasClusterPermission(cluster, 'slurm-api-manage')"
    class="rounded-lg border border-gray-200 px-4 py-3 text-sm text-gray-800 dark:border-gray-700 dark:text-gray-100"
    @toggle="load"
  >
    <summary class="cursor-pointer font-semibold">Advanced Slurm operations</summary>
    <form class="mt-3 space-y-3" @submit.prevent="submit">
      <p v-if="busy && !loaded" role="status">Loading available operations…</p>
      <template v-if="loaded">
        <label class="block"
          >Search operations
          <input
            v-model="filter"
            type="search"
            class="mt-1 block w-full rounded-md dark:bg-gray-800"
            placeholder="e.g. associations, licenses, wckeys"
          />
        </label>
        <label class="block"
          >Operation
          <select
            v-model="selected"
            class="mt-1 block w-full rounded-md dark:bg-gray-800"
            @change="select"
          >
            <option :value="undefined">Choose an operation ({{ available.length }})</option>
            <option
              v-for="operation in available"
              :key="`${operation.method} ${operation.path}`"
              :value="operation"
            >
              {{ operation.method }} {{ operation.path }} — {{ operation.summary }}
            </option>
          </select>
        </label>
        <template v-if="selected">
          <label v-for="parameter in pathParameters" :key="parameter" class="block"
            >{{ parameter }}
            <input
              v-model="parameters[parameter]"
              class="mt-1 block w-full rounded-md dark:bg-gray-800"
              required
            />
          </label>
          <label class="block"
            >Query parameters (JSON)
            <textarea
              v-model="query"
              class="mt-1 block w-full rounded-md font-mono dark:bg-gray-800"
              rows="2"
              placeholder="{}"
            />
          </label>
          <label v-if="canSendBody" class="block"
            >Request body (JSON)
            <textarea
              v-model="body"
              class="mt-1 block w-full rounded-md font-mono dark:bg-gray-800"
              rows="5"
              placeholder="{}"
            />
          </label>
          <label class="flex items-center gap-2"
            ><input v-model="confirmed" type="checkbox" class="rounded" /> Run this operation with
            the cluster Agent credential</label
          >
          <button
            :disabled="busy || !confirmed"
            type="submit"
            class="bg-slurmweb-dark rounded-md px-3 py-2 font-semibold text-white disabled:opacity-50"
          >
            Run operation
          </button>
        </template>
      </template>
      <p v-if="error" role="alert" class="text-red-700 dark:text-red-300">{{ error }}</p>
      <div v-if="result" aria-live="polite">
        <p>HTTP {{ result.status }}</p>
        <pre class="mt-2 max-h-80 overflow-auto rounded-md bg-gray-100 p-3 dark:bg-gray-800">{{
          JSON.stringify(result.data, null, 2)
        }}</pre>
      </div>
    </form>
  </details>
</template>
