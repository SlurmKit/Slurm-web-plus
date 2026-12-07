<!-- SPDX-License-Identifier: MIT -->

<script setup lang="ts">
import { t } from '@/locales'
import { computed, ref, watch } from 'vue'
import { Dialog, DialogPanel, DialogTitle } from '@headlessui/vue'
import { useGatewayAPI } from '@/composables/GatewayAPI'
import { useRuntimeStore } from '@/stores/runtime'
import SuggestedInput from './SuggestedInput.vue'
import { actions, type Action, type ActionKey, type Field } from './actions'

const props = defineProps<{
  cluster: string
  action: ActionKey
  target?: string
  initial?: Record<string, string | number>
}>()
const emit = defineEmits<{ saved: [] }>()
const runtime = useRuntimeStore()
const gateway = useGatewayAPI()
const definition = computed<Action>(() => actions[props.action])
const allowed = computed(() =>
  runtime.hasClusterPermission(props.cluster, definition.value.permission)
)
const open = ref(false)
const busy = ref(false)
const error = ref('')
const standard = computed(() => definition.value.fields?.filter((field) => !field.advanced) || [])
const advanced = computed(() => definition.value.fields?.filter((field) => field.advanced) || [])
const inputClass = 'material-input'
const suggestions = ref<Record<string, string[]>>({})
const sources: Record<string, () => Promise<string[]>> = {
  partition: async () => (await gateway.partitions(props.cluster)).map((item) => item.name),
  qos: async () => (await gateway.qos(props.cluster)).map((item) => item.name),
  account: async () => {
    try {
      return (await gateway.accounts(props.cluster)).map((item) => item.name)
    } catch {
      return (await gateway.associations(props.cluster)).map((item) => item.account)
    }
  },
  user: async () => {
    const results = await Promise.allSettled([gateway.users(), gateway.associations(props.cluster)])
    const [directory, associations] = results
    return [
      ...(directory?.status === 'fulfilled' ? directory.value.map((item) => item.login) : []),
      ...(associations?.status === 'fulfilled' ? associations.value.map((item) => item.user) : [])
    ]
  },
  nodes: async () => (await gateway.nodes(props.cluster)).map((item) => item.name)
}
let generation = 0

function sourceFor(field: Field) {
  if (field.name === 'name' && ['partitionDelete', 'partitionSave'].includes(props.action))
    return 'partition'
  return { default_qos: 'qos', accounts: 'account', users: 'user' }[field.name] ?? field.name
}

function readonlyField(field: Field) {
  return (field.name === 'name' || field.immutable) && props.initial?.[field.name] !== undefined
}

function fieldSuggestions(field: Field) {
  const key = sourceFor(field)
  return readonlyField(field) || !sources[key] ? undefined : (suggestions.value[key] ?? [])
}

async function loadSuggestions() {
  const current = ++generation
  suggestions.value = {}
  const keys = new Set(
    definition.value.fields?.filter((field) => !readonlyField(field)).map(sourceFor)
  )
  await Promise.all(
    [...keys].map(async (key) => {
      const load = sources[key]
      if (!load) return
      try {
        const options = await load()
        if (current === generation && open.value) {
          suggestions.value[key] = [...new Set(options.filter(Boolean))].sort((a, b) =>
            a.localeCompare(b, undefined, { numeric: true })
          )
        }
      } catch {
        // Permissions and older Slurm installations may limit candidate data.
      }
    })
  )
}

watch(
  () => [props.cluster, props.action, props.target],
  () => {
    open.value = false
  }
)

function openDialog() {
  error.value = ''
  open.value = true
  void loadSuggestions()
}

function closeDialog() {
  if (!busy.value) open.value = false
}

function initialValue(field: Field) {
  return props.initial?.[field.name] ?? (field.name === 'script' ? '#!/bin/bash\n' : '')
}

async function submit(event: Event) {
  if (busy.value || !allowed.value) return
  busy.value = true
  error.value = ''
  const cluster = props.cluster
  try {
    const form = new FormData(event.currentTarget as HTMLFormElement)
    const data: Record<string, string | number> = {}
    for (const field of definition.value.fields || []) {
      const entry = form.get(field.name)
      if (typeof entry !== 'string') continue
      const value = field.type === 'textarea' ? entry : entry.trim()
      if (
        props.initial &&
        field.name !== 'name' &&
        !field.immutable &&
        String(initialValue(field)) === value &&
        field.name !== 'priority'
      )
        continue
      if (!value && !(props.initial && field.name === 'description' && initialValue(field) !== ''))
        continue
      if (field.type === 'number') data[field.name] = Number(value)
      else if (field.type === 'datetime-local')
        data[field.name] = Math.floor(new Date(value).getTime() / 1000)
      else data[field.name] = value
    }
    const targetField = definition.value.targetField
    const target = targetField ? String(data[targetField] || '') : props.target
    if (targetField) delete data[targetField]
    const result = await gateway.manage(cluster, definition.value.operation, data, target)
    if (result.failed_jobs?.length) {
      error.value = t('Slurm could not requeue: {jobs}', { jobs: result.failed_jobs.join(', ') })
      return
    }
    if (props.cluster === cluster) {
      open.value = false
      runtime.reportInfo(
        result.job_id === undefined
          ? t('Slurm operation completed')
          : t('Job {id} submitted', { id: result.job_id })
      )
      emit('saved')
    }
  } catch (reason) {
    error.value = reason instanceof Error ? reason.message : t('Slurm operation failed')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <button
    v-if="allowed"
    type="button"
    class="material-action disabled:opacity-50"
    :class="
      definition.destructive
        ? 'text-red-700 ring-red-300 hover:bg-red-50 dark:text-red-300 dark:hover:bg-red-950'
        : 'material-action-neutral'
    "
    :disabled="busy"
    @click="openDialog"
  >
    {{ t(definition.label) }}
  </button>
  <Dialog v-if="open && allowed" :open="open" class="relative z-[80]" @close="closeDialog">
    <div class="fixed inset-0 bg-gray-900/65" aria-hidden="true" />
    <div class="fixed inset-0 overflow-y-auto p-4">
      <div class="flex min-h-full items-center justify-center">
        <DialogPanel class="material-dialog">
          <DialogTitle class="mb-2 text-lg font-semibold">{{ t(definition.label) }}</DialogTitle>
          <p v-if="target || props.initial?.name" class="text-sm text-gray-600 dark:text-gray-300">
            {{ target || props.initial?.name }}
          </p>
          <p v-if="definition.message" class="mt-2 text-sm text-gray-600 dark:text-gray-300">
            {{ t(definition.message) }}
          </p>
          <form class="mt-4 space-y-4" @submit.prevent="submit">
            <template v-for="field in standard" :key="field.name">
              <label class="block text-sm font-medium">
                {{ t(field.label) }}
                <SuggestedInput
                  v-if="fieldSuggestions(field)"
                  :key="field.name"
                  :name="field.name"
                  :label="t(field.label)"
                  :initial="String(initialValue(field))"
                  :options="fieldSuggestions(field)!"
                  :multiple="['accounts', 'users', 'nodes'].includes(field.name)"
                  :required="field.required"
                  :placeholder="field.placeholder"
                />
                <textarea
                  v-else-if="field.type === 'textarea'"
                  :name="field.name"
                  :value="initialValue(field)"
                  :required="field.required"
                  :class="inputClass"
                  rows="5"
                />
                <input
                  v-else
                  :name="field.name"
                  :type="field.type || 'text'"
                  :value="initialValue(field)"
                  :placeholder="field.placeholder"
                  :required="field.required"
                  :min="field.min"
                  :max="field.max"
                  :readonly="readonlyField(field)"
                  :class="inputClass"
                />
              </label>
            </template>
            <details
              v-if="advanced.length"
              class="rounded-md border border-gray-200 p-3 text-sm dark:border-gray-700"
            >
              <summary class="cursor-pointer font-medium">{{ t('Advanced options') }}</summary>
              <label v-for="field in advanced" :key="field.name" class="mt-3 block">
                {{ t(field.label) }}
                <SuggestedInput
                  v-if="fieldSuggestions(field)"
                  :key="field.name"
                  :name="field.name"
                  :label="t(field.label)"
                  :initial="String(initialValue(field))"
                  :options="fieldSuggestions(field)!"
                  :multiple="['accounts', 'users', 'nodes'].includes(field.name)"
                  :required="field.required"
                  :placeholder="field.placeholder"
                />
                <input
                  v-else
                  :name="field.name"
                  :type="field.type || 'text'"
                  :value="initialValue(field)"
                  :min="field.min"
                  :max="field.max"
                  :placeholder="field.placeholder"
                  :class="inputClass"
                />
              </label>
            </details>
            <p v-if="error" role="alert" class="text-sm text-red-700 dark:text-red-300">
              {{ error }}
            </p>
            <div class="flex justify-end gap-3">
              <button
                class="rounded-md px-3 py-2 text-sm ring-1 ring-gray-300 dark:ring-gray-600"
                type="button"
                :disabled="busy"
                @click="open = false"
              >
                {{ t('Cancel') }}
              </button>
              <button
                :class="
                  definition.destructive
                    ? 'bg-red-700 hover:bg-red-600'
                    : 'bg-slurmweb-dark hover:bg-slurmweb'
                "
                class="rounded-md px-3 py-2 text-sm font-semibold text-white disabled:opacity-50"
                type="submit"
                :disabled="busy"
              >
                {{
                  busy
                    ? t('Working…')
                    : definition.fields &&
                        props.initial &&
                        !definition.fields.every((field) => field.immutable)
                      ? t('Save changes')
                      : t(definition.label)
                }}
              </button>
            </div>
          </form>
        </DialogPanel>
      </div>
    </div>
  </Dialog>
</template>
