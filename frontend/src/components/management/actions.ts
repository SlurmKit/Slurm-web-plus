// SPDX-License-Identifier: MIT

type Field = {
  name: string
  label: string
  type?: 'number' | 'textarea' | 'datetime-local'
  required?: boolean
  min?: number
  max?: number
  placeholder?: string
  advanced?: boolean
  immutable?: boolean
}

type Action = {
  operation: string
  label: string
  permission: string
  message?: string
  fields?: Field[]
  destructive?: boolean
  targetField?: string
}

const qosFields: Field[] = [
  { name: 'name', label: 'Name', required: true },
  { name: 'priority', label: 'Priority', type: 'number', min: 0, max: 4294967293, required: true },
  { name: 'description', label: 'Description' },
  {
    name: 'max_wall_minutes',
    label: 'Maximum time per job (minutes)',
    type: 'number',
    min: 0,
    advanced: true
  }
]
const jobOptions: Field[] = [
  { name: 'partition', label: 'Partition' },
  { name: 'qos', label: 'QoS' },
  { name: 'time_limit', label: 'Time limit (minutes)', type: 'number', min: 1 }
]
const accountFields: Field[] = [
  { name: 'name', label: 'Account name', required: true },
  { name: 'description', label: 'Description' },
  { name: 'organization', label: 'Organization', advanced: true }
]

const associationFields: Field[] = [
  { name: 'account', label: 'Account name', required: true, immutable: true },
  { name: 'user', label: 'Slurm user', required: true, immutable: true },
  { name: 'partition', label: 'Partition', immutable: true },
  { name: 'default_qos', label: 'Default QoS' },
  { name: 'max_jobs', label: 'Maximum running jobs', type: 'number', min: 0 },
  { name: 'max_wall_minutes', label: 'Maximum time per job (minutes)', type: 'number', min: 0 },
  { name: 'priority', label: 'Association priority', type: 'number', min: 0, advanced: true }
]

export const actions = {
  jobsRequeue: {
    operation: 'jobs-requeue',
    label: 'Requeue selected jobs',
    permission: 'jobs-manage',
    message:
      'Slurm will return the selected jobs to the queue. Running jobs may restart from the beginning.',
    fields: [{ name: 'jobs', label: 'Selected jobs', required: true, immutable: true }]
  },
  associationAdd: {
    operation: 'association-save',
    label: 'Add account association',
    permission: 'accounts-manage',
    fields: associationFields
  },
  associationEdit: {
    operation: 'association-save',
    label: 'Edit account association',
    permission: 'accounts-manage',
    fields: associationFields
  },
  associationDelete: {
    operation: 'association-delete',
    label: 'Remove account association',
    permission: 'accounts-manage',
    destructive: true,
    message: 'Remove this user association from the account?'
  },
  accountEdit: {
    operation: 'account-save',
    label: 'Edit account',
    permission: 'accounts-manage',
    fields: accountFields
  },
  nodeEdit: {
    operation: 'node-update',
    label: 'Edit node properties',
    permission: 'nodes-manage',
    fields: [
      { name: 'comment', label: 'Comment' },
      { name: 'features', label: 'Available features (comma-separated)' }
    ]
  },
  reservationEdit: {
    operation: 'reservation-update',
    label: 'Edit reservation',
    permission: 'reservations-manage',
    fields: [
      { name: 'duration', label: 'Duration (minutes)', type: 'number', min: 1 },
      { name: 'comment', label: 'Comment' }
    ]
  },
  qosCreate: {
    operation: 'qos-save',
    label: 'Add QoS',
    permission: 'qos-manage',
    fields: qosFields
  },
  qosEdit: {
    operation: 'qos-save',
    label: 'Edit QoS',
    permission: 'qos-manage',
    fields: qosFields
  },
  qosDelete: {
    operation: 'qos-delete',
    label: 'Delete QoS',
    permission: 'qos-manage',
    destructive: true,
    message: 'Delete this QoS from Slurm accounting?'
  },
  nodeDrain: {
    operation: 'node-drain',
    label: 'Drain node',
    permission: 'nodes-manage',
    message: 'Running jobs can finish. Slurm will stop assigning new jobs to this node.',
    fields: [{ name: 'reason', label: 'Reason', required: true }]
  },
  nodeResume: {
    operation: 'node-resume',
    label: 'Resume node',
    permission: 'nodes-manage',
    message: 'Allow Slurm to schedule jobs on this node again?'
  },
  jobSubmit: {
    operation: 'job-submit',
    label: 'Submit job',
    permission: 'jobs-submit',
    fields: [
      { name: 'name', label: 'Job name', required: true },
      {
        name: 'current_working_directory',
        label: 'Working directory on the cluster',
        required: true,
        placeholder: '/home/your-user'
      },
      { name: 'script', label: 'Batch script', type: 'textarea', required: true },
      ...jobOptions,
      { name: 'account', label: 'Account', advanced: true },
      { name: 'cpus_per_task', label: 'CPUs per task', type: 'number', min: 1, advanced: true }
    ]
  },
  jobEdit: {
    operation: 'job-update',
    label: 'Edit job settings',
    permission: 'jobs-manage',
    fields: [
      ...jobOptions,
      {
        name: 'nice',
        label: 'Nice adjustment',
        type: 'number',
        min: -2147483645,
        max: 2147483645,
        advanced: true
      },
      {
        name: 'site_factor',
        label: 'Site factor',
        type: 'number',
        min: -2147483645,
        max: 2147483645,
        advanced: true
      },
      {
        name: 'priority',
        label: 'Fixed priority',
        type: 'number',
        min: 0,
        max: 4294967293,
        advanced: true
      }
    ],
    message: 'Fill in the settings you want to change.'
  },
  jobRequeue: {
    operation: 'job-requeue',
    label: 'Requeue job',
    permission: 'jobs-manage',
    message: 'Slurm will return the job to the queue. A running job may restart from the beginning.'
  },
  reservationCreate: {
    operation: 'reservation-create',
    label: 'Create reservation',
    permission: 'reservations-manage',
    fields: [
      { name: 'name', label: 'Reservation name', required: true },
      { name: 'start_time', label: 'Start time (local)', type: 'datetime-local', required: true },
      { name: 'duration', label: 'Duration (minutes)', type: 'number', min: 1, required: true },
      { name: 'nodes', label: 'Nodes', placeholder: 'node[01-04]', required: true },
      { name: 'users', label: 'Users (comma-separated)' },
      { name: 'accounts', label: 'Accounts (comma-separated)' }
    ]
  },
  reservationDelete: {
    operation: 'reservation-delete',
    label: 'Delete reservation',
    permission: 'reservations-manage',
    destructive: true,
    message: 'Delete this reservation?'
  },
  accountCreate: {
    operation: 'account-save',
    label: 'Add account',
    permission: 'accounts-manage',
    fields: accountFields
  },
  accountDelete: {
    operation: 'account-delete',
    label: 'Delete account',
    permission: 'accounts-manage',
    destructive: true,
    message: 'Delete this account from Slurm accounting?'
  },
  userSave: {
    operation: 'user-save',
    label: 'Add user',
    permission: 'users-manage',
    fields: [
      { name: 'name', label: 'Slurm user', required: true },
      { name: 'account', label: 'Default account' }
    ]
  },
  userDelete: {
    operation: 'user-delete',
    label: 'Delete user',
    permission: 'users-manage',
    destructive: true,
    message: 'Delete this user from Slurm accounting?'
  },
  partitionSave: {
    operation: 'partition-save',
    label: 'Save partition',
    permission: 'partitions-manage',
    fields: [
      { name: 'name', label: 'Partition name', required: true },
      { name: 'nodes', label: 'Nodes', required: true, placeholder: 'node[01-04]' },
      { name: 'tier', label: 'Priority tier', type: 'number', min: 0, max: 65533, advanced: true }
    ]
  },
  partitionDelete: {
    operation: 'partition-delete',
    label: 'Delete partition',
    targetField: 'name',
    permission: 'partitions-manage',
    destructive: true,
    fields: [{ name: 'name', label: 'Partition name', required: true }],
    message: 'Delete this scheduler partition?'
  },
  reconfigure: {
    operation: 'reconfigure',
    label: 'Reload Slurm configuration',
    permission: 'scheduler-manage',
    message: 'Reload the configuration files already deployed to the controller?'
  }
} satisfies Record<string, Action>

export type ActionKey = keyof typeof actions
export type { Action, Field }
