# Implementation checks

Use only relevant fields; infer available information and populate notes yourself.

For consequential tutorial steps record source timestamp/section, intended result, prerequisite or earlier step, existing state, and observable check. Select the smallest complete path to the user outcome. Check version-sensitive syntax with official documentation. Block dependent steps when a prerequisite is missing; continue independent branches.

For API tutorials record method, selected endpoint, declared inputs, expected status/response, captures for later requests, and the evidence for expectations. Capture only returned and validated values. Use the authorized test service or local fixture with suitable timeouts and response limits. Failed prerequisites stop dependent requests; never fabricate values. Exclude credentials and sensitive payloads from receipts.

Before consequential mutation record affected file/service, prior state or backup, intended change, and recovery action. On retries or resume inspect current state and prior receipts. Identify whether an action is repeatable; creation, sending, payment, deployment and migration need duplicate-action protection or review. Routine file edits need no extra approval checkpoint.

Handoff: target, done/waiting/failed steps, expected versus actual results, evidence paths, exact next action, normal run command, and recovery action where relevant. Static configuration checks do not establish runtime success. Preserve original acceptance criteria when fixing failures.
