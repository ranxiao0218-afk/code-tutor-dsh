import assert from 'node:assert/strict'
import test from 'node:test'
import { apply, inject } from '../index.js'

function mount() {
  const skills = new Map()
  const sections = new Map()
  const disposers = []
  const register = registry => entry => {
    assert.ok(!registry.has(entry.name))
    registry.set(entry.name, entry)
    return () => registry.delete(entry.name)
  }
  apply({
    effect: setup => disposers.push(setup()),
    skills: { register: register(skills) },
    systemPrompt: { section: register(sections) },
  })
  return { skills, sections, dispose: () => disposers.forEach(fn => fn()) }
}

test('the trigger points to a registered model- and user-invocable skill', () => {
  assert.deepEqual(inject, ['skills', 'systemPrompt'])
  const { skills, sections } = mount()
  const skill = skills.get('code-tutor')
  assert.equal(skill.invocation.modelInvocable, true)
  assert.equal(skill.invocation.userInvocable, true)
  const trigger = sections.get('plugin:code-tutor')
  assert.ok(trigger.text.includes(`name: "${skill.name}"`))
  assert.equal(trigger.order, 700)
  assert.equal(skill.content.match(/^### /gm)?.length, 3)
})

test('unmounting one context releases its registrations and leaves the other intact', () => {
  const first = mount()
  const second = mount()
  first.dispose()
  assert.equal(first.skills.size, 0)
  assert.equal(first.sections.size, 0)
  assert.equal(second.skills.size, 1)
  assert.equal(second.sections.size, 1)
  second.dispose()
})
