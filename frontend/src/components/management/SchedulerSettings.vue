<!-- SPDX-License-Identifier: MIT -->

<script setup lang="ts">
import { t } from '@/locales'
import { computed, ref, watch } from 'vue'
import { useGatewayAPI } from '@/composables/GatewayAPI'
import { useRuntimeStore } from '@/stores/runtime'
import ManagementAction from './ManagementAction.vue'

const props = defineProps<{ cluster: string }>()
const gateway = useGatewayAPI()
const runtime = useRuntimeStore()
const allowed = computed(() => runtime.hasClusterPermission(props.cluster, 'scheduler-manage'))
const settings = ref<Record<string, string | number>>({})
const error = ref('')
const labels = {
  PriorityType: 'Scheduler priority type',
  PriorityWeightQOS: 'QoS weight',
  PriorityWeightAge: 'Wait time weight',
  PriorityMaxAge: 'Time to maximum wait age',
  PreemptMode: 'Preemption mode'
}

async function refresh() {
  error.value = ''
  try {
    settings.value = await gateway.schedulerSettings(props.cluster)
  } catch (reason) {
    error.value = reason instanceof Error ? reason.message : t('Unable to read scheduling settings')
  }
}
watch(
  allowed,
  (permitted) => {
    if (permitted) void refresh()
  },
  { immediate: true }
)
</script>

<template>
  <section
    v-if="allowed"
    class="rounded-lg border border-gray-200 p-4 text-sm text-gray-800 dark:border-gray-700 dark:text-gray-100"
  >
    <h2 class="text-base font-semibold">{{ t('Priority settings') }}</h2>
    <dl class="my-3 grid gap-2 sm:grid-cols-2">
      <div
        v-for="(label, key) in labels"
        :key="key"
        class="flex justify-between gap-2 border-b border-gray-200 py-2 sm:pr-3 dark:border-gray-700"
      >
        <dt>{{ t(label) }}</dt>
        <dd class="font-mono">{{ settings[key] ?? '—' }}</dd>
      </div>
    </dl>
    <p v-if="error" role="alert" class="mb-3 text-red-700 dark:text-red-300">{{ error }}</p>
    <ManagementAction :cluster="cluster" action="reconfigure" @saved="refresh" />
  </section>
</template>
