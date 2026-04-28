---
title: AiTM Phishing
slug: aitm-phishing
topics:
- aitm
- phishing
- token-theft
- m365
source_revisions:
- src-ef4c197e28dc-646d10310fe7
- src-14c2b7d9195c-40d26dbfacf2
- src-f395ccf74c78-5e4fea5726b3
last_compiled: '2026-04-28T08:08:40Z'
staleness_inputs: []
---

# AiTM Phishing

## Executive Summary

- The attacker was observed initiating another phishing campaign from the mailbox of one of the users who was compromised by the second AiTM attack. [src:src-ef4c197e28dc-646d10310fe7]
- Microsoft 365 Defender detects suspicious activities related to AiTM phishing attacks and their follow-on activities, such as session cookie theft and attempts to use the stolen cookie to sign into Exchange Online. [src:src-ef4c197e28dc-646d10310fe7]
- Our investigation into an AiTM phishing attack using the Storm-1167 AiTM kit uncovered details of a campaign that led to BEC activity. [src:src-ef4c197e28dc-646d10310fe7]
- Because AiTM phishing attacks are complex threats, they require solutions that leverage signals from multiple sources. [src:src-ef4c197e28dc-646d10310fe7]
- Following the initial compromise, the attackers leveraged trusted internal identities from the target to conduct large‑scale intra‑organizational and external phishing, significantly expanding the scope of the campaign. [src:src-14c2b7d9195c-40d26dbfacf2]

## Tradecraft

- When the attacker is prompted with MFA in the authentication session, the attacker modified the phishing page into a forged MFA page (as seen below). [src:src-ef4c197e28dc-646d10310fe7]
- Microsoft 365 Defender uses its cross-domain visibility to detect malicious activities related to AiTM, such as session cookie theft and attempts to use stolen cookies for signing in. [src:src-ef4c197e28dc-646d10310fe7]
- Affected organizations need to revoke session cookies and roll back MFA modifications made by the threat actor. [src:src-ef4c197e28dc-646d10310fe7]
- Impacted organizations in the energy sector must additionally revoke active session cookies and remove attacker-created inbox rules used to evade detection. [src:src-14c2b7d9195c-40d26dbfacf2]
- Microsoft Defender XDR uses its cross-domain visibility to detect malicious activities related to AiTM, such as session cookie theft and attempts to use stolen cookies for signing in. [src:src-14c2b7d9195c-40d26dbfacf2]
- Revoking session cookies in addition to resetting passwords. [src:src-14c2b7d9195c-40d26dbfacf2]
- The attacker later signed in with another IP address and created an Inbox rule with parameters to delete all incoming emails on the user’s mailbox and marked all the emails as read. [src:src-14c2b7d9195c-40d26dbfacf2]

## Detection Opportunities

- Continuously monitor suspicious or anomalous activities. [src:src-ef4c197e28dc-646d10310fe7]
- Hunt for sign-in attempts with suspicious characteristics (for example, location, ISP, user agent, and use of anonymizer services). [src:src-ef4c197e28dc-646d10310fe7]
- Microsoft Defender Experts is part of Microsoft’s global network of more than 8,000 security analysts and researchers who, through our managed services like Microsoft Defender Experts for Hunting, help extend. [src:src-ef4c197e28dc-646d10310fe7]
- Proactively hunting for and quickly responding to threats thus becomes an even more important aspect in securing organization networks because it provides an added layer to other security remediations and can help. [src:src-ef4c197e28dc-646d10310fe7]
- Monitor suspicious or anomalous activities in Microsoft Entra ID Protection. [src:src-14c2b7d9195c-40d26dbfacf2]

### KQL

```kql
AADUserRiskEvents
| where RiskEventType contains "unfamiliar" or RiskEventType contains "anomalous"
| where IpAddress == "x"
```
Source: [src:src-f395ccf74c78-5e4fea5726b3]

## Response Checklist

- For hybrid accounts, reset the user password twice as described in Revoke user access in Microsoft Entra ID . [src:src-f395ccf74c78-5e4fea5726b3]
- In the Azure portal for the cloud accounts, reset account passwords. [src:src-f395ccf74c78-5e4fea5726b3]
- Review the following sections for guidance on triggers, the investigation checklists, and more. [src:src-f395ccf74c78-5e4fea5726b3]
- Review the items for sensitive information or hardcoded credentials as demonstrated in the following SharePoint example. [src:src-f395ccf74c78-5e4fea5726b3]

## Tooling And Commands

No source-backed tool or command evidence is available yet

## Source Notes

- `src-14c2b7d9195c-40d26dbfacf2`: Resurgence of a multi‑stage AiTM phishing and BEC campaign abusing SharePoint  | Microsoft Security Blog [src:src-14c2b7d9195c-40d26dbfacf2]
- `src-ef4c197e28dc-646d10310fe7`: Detecting and mitigating a multi-stage AiTM phishing and BEC campaign | Microsoft Security Blog [src:src-ef4c197e28dc-646d10310fe7]
- `src-f395ccf74c78-5e4fea5726b3`: Token theft playbook | Microsoft Learn [src:src-f395ccf74c78-5e4fea5726b3]
