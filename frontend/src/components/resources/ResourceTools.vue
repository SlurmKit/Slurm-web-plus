<!-- SPDX-License-Identifier: MIT -->
<script setup lang="ts">
import { ref } from 'vue'
import { useGatewayAPI } from '@/composables/GatewayAPI'
import { t } from '@/locales'

const { cluster } = defineProps<{ cluster: string }>()
const gateway = useGatewayAPI()
const input = ref('')
const output = ref('')
const converting = ref(false)
const conversionError = ref('')
const licenses = ref<Array<{ LicenseName: string; Total: number; Used: number; Free: number }>>()
const loading = ref(false)
const licenseError = ref('')

async function convert(expand: boolean) {
  if (!input.value.trim() || converting.value) return
  converting.value = true
  output.value = ''
  conversionError.value = ''
  try {
    if (expand) {
      const result = await gateway.manage<{ hostnames: string[] }>(cluster, 'hostlist-expand', {
        hostlist: input.value
      })
      output.value = result.hostnames.join('\n')
    } else {
      const result = await gateway.manage<{ hostlist: string }>(cluster, 'hostlist-compress', {
        hostnames: input.value
      })
      output.value = result.hostlist
    }
  } catch (error) {
    conversionError.value = error instanceof Error ? error.message : t('Slurm operation failed')
  } finally {
    converting.value = false
  }
}

async function loadLicenses() {
  if (loading.value) return
  loading.value = true
  licenseError.value = ''
  try {
    licenses.value =
      (
        await gateway.manage<{ licenses: NonNullable<typeof licenses.value> | null }>(
          cluster,
          'licenses-list',
          {}
        )
      ).licenses ?? []
  } catch (error) {
    licenseError.value = error instanceof Error ? error.message : t('Slurm operation failed')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <section class="mb-6 grid gap-4 lg:grid-cols-2">
    <details class="rounded-lg border border-gray-200 p-4 text-sm dark:border-gray-700">
      <summary class="cursor-pointer font-semibold">{{ t('Hostlist converter') }}</summary>
      <label class="mt-3 block">
        {{ t('Node names or hostlist') }}
        <textarea
          v-model="input"
          class="mt-1 block w-full rounded-md dark:bg-gray-800"
          rows="3"
          placeholder="node[01-04]"
        />
      </label>
      <div class="my-3 flex flex-wrap gap-2">
        <button
          type="button"
          class="rounded-md border px-3 py-2 disabled:opacity-50"
          :disabled="converting || !input.trim()"
          @click="convert(true)"
        >
          {{ t('Expand hostlist') }}
        </button>
        <button
          type="button"
          class="rounded-md border px-3 py-2 disabled:opacity-50"
          :disabled="converting || !input.trim()"
          @click="convert(false)"
        >
          {{ t('Compress node names') }}
        </button>
      </div>
      <p v-if="conversionError" role="alert" class="text-red-700 dark:text-red-300">
        {{ conversionError }}
      </p>
      <textarea
        v-if="output"
        :value="output"
        :aria-label="t('Converted hostlist')"
        class="block w-full rounded-md font-mono dark:bg-gray-800"
        rows="3"
        readonly
      />
    </details>
    <details
      class="rounded-lg border border-gray-200 p-4 text-sm dark:border-gray-700"
      @toggle="($event.currentTarget as HTMLDetailsElement).open && !licenses && loadLicenses()"
    >
      <summary class="cursor-pointer font-semibold">{{ t('License usage') }}</summary>
      <button
        type="button"
        class="my-3 rounded-md border px-3 py-2 disabled:opacity-50"
        :disabled="loading"
        @click="loadLicenses"
      >
        {{ t('Refresh') }}
      </button>
      <p v-if="licenseError" role="alert" class="text-red-700 dark:text-red-300">
        {{ licenseError }}
      </p>
      <p v-else-if="loading" role="status">{{ t('Loading') }}</p>
      <p v-else-if="licenses?.length === 0">{{ t('No licenses configured') }}</p>
      <table v-else-if="licenses?.length" class="w-full text-left">
        <thead>
          <tr>
            <th>{{ t('Name') }}</th>
            <th>{{ t('Total') }}</th>
            <th>{{ t('Used') }}</th>
            <th>{{ t('Free') }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="license in licenses" :key="license.LicenseName">
            <td>{{ license.LicenseName }}</td>
            <td>{{ license.Total }}</td>
            <td>{{ license.Used }}</td>
            <td>{{ license.Free }}</td>
          </tr>
        </tbody>
      </table>
    </details>
  </section>
</template>
