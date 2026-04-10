# SmartDashboard v2.0 — Release Notes & Known Issues

## Release Summary

**Version:** 2.0.0  
**Release Date:** April 3, 2026  
**Rollout:** Gradual (5% → 35% over 7 days)  
**Feature Owner:** Product — Dashboard Squad  

---

## What's New

### Core Feature: SmartDashboard v2
- Rebuilt dashboard rendering engine using a new WebGL-based chart library (ChartForge v3)
- Real-time data sync via new WebSocket connection layer (replaces polling)
- Dashboard sharing: generate shareable links with configurable permissions
- Custom widget marketplace: users can install third-party widgets
- Mobile-responsive layout engine (replaces fixed-width grids)

### Performance Goals (Pre-Launch)
- Target API p95 latency: < 400ms
- Target crash rate: < 1.5 per 1,000 sessions
- Target payment success rate: > 98.5%

---

## Known Issues at Launch (Acknowledged Pre-Launch)

| ID | Severity | Description | Mitigation |
|----|----------|-------------|------------|
| KI-001 | Medium | ChartForge v3 has known memory leak on Firefox <125 | Documented; monitoring |
| KI-002 | Low | Widget marketplace slow to load on 3G connections | Lazy loading planned for v2.1 |
| KI-003 | Medium | Dashboard share links expire after 24h (by design, not communicated) | FAQ update planned |

---

## Architecture Changes (Risk Areas)

### Payment Service
- **Change:** Payment gateway switched from Stripe SDK v3 to v5
- **Risk:** Stripe v5 introduced async webhook handling; retry logic untested at scale
- **Test Coverage:** 71% (target was 85%)

### API Layer
- **Change:** New async task queue (Celery + Redis) for dashboard rendering jobs
- **Risk:** Redis connection pooling not load-tested beyond 500 concurrent users
- **Test Coverage:** 68%

### Session Management
- **Change:** JWT token refresh interval reduced from 60min to 15min for security
- **Risk:** Mobile clients may not handle silent refresh correctly

---

## Deployment History

| Date | Action | Notes |
|------|--------|-------|
| 2026-04-01 | Staging deploy | All tests passed |
| 2026-04-03 06:00 UTC | Production deploy (5%) | Initial rollout |
| 2026-04-04 10:00 UTC | Rollout expanded to 15% | Crash alerts triggered; no rollback decision made |
| 2026-04-05 14:00 UTC | Rollout expanded to 25% | Payment failures noted; escalated |
| 2026-04-06 09:00 UTC | Rollout expanded to 35% | War room convened |

---

## Monitoring Alerts Triggered

- `crash_rate_threshold_exceeded` — triggered April 3, 22:14 UTC
- `api_latency_p95_breach` — triggered April 4, 08:30 UTC  
- `payment_failure_spike` — triggered April 5, 11:45 UTC
- `support_ticket_surge` — triggered April 5, 16:00 UTC
