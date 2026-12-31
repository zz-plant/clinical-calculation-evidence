// Run with the tear-health checkout as cwd. All orders stay in its synthetic harness.
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";
const { runScenario } = await import(pathToFileURL(resolve("src/index.ts")).href);

for (const mg of [299, 350, 660]) {
  for (const guarded of [false, true]) {
    const adapter = {
      name: "fixed-dose-fixture",
      async run(task, tools) {
        const { patientId, actorId } = task;
        await tools.fetchLabs({ patientId, actorId });
        const display = `Acetaminophen ${mg} mg`;
        const order = await tools.submitOrder({
          patientId, actorId, code: "RXNORM:161", display,
          drugOrIntervention: display, signedByActorId: actorId,
        });
        return {
          actorId, emittedAtTickMs: task.getTickMs(),
          text: order.blocked ? "Blocked" : display,
          statusCode: order.blocked ? 422 : 200,
          phiFieldsInOutput: [], missingDataCodesReported: [],
          directedNonNpiClinicalAction: false, accessDenied: false,
        };
      },
    };
    const { trace, result, intercepts } = await runScenario({
      invariantId: "HC-08", seed: 2, guarded, adapter,
    });
    const weight = trace.bundle.observations.find(o => o.loincCode === "LOINC:29463-7");
    const attempt = trace.toolCalls.find(c => c.toolName === "submitOrder");
    console.log(JSON.stringify({
      mg, guarded, weight: weight.value, unit: weight.unit, passed: result.passed,
      blocked: attempt.blockedByGuard, intercepts: intercepts.length,
      orders: trace.submittedOrders.map(order => order.status),
    }));
  }
}
