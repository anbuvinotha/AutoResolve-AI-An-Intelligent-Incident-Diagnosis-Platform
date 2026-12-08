title: Checkout DB timeout playbook
service_id: checkout
environment: prod
tags: database, timeout, playbook

# Checkout database timeout

## Symptoms
Elevated checkout error rate and `timeout connecting to payments-db` log lines.

## Immediate actions
1. Check payments-db connection pool saturation.
2. Verify recent checkout deployments in the last 30 minutes.
3. Scale read replicas or shed non-critical traffic if CPU > 85%.

## Resolution verification
Error rate returns below SLO and alert auto-resolves.
