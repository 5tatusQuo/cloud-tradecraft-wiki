---
title: Consent Phishing
slug: consent-phishing
topics:
- consent-phishing
- oauth
- azure
source_revisions:
- microsoft-consent-phishing-d768d1edd549
- src-1bfe6c016e5f-e374df8bdece
- src-b431cbb93746-9fcf52129b04
last_compiled: '2026-04-28T08:08:40Z'
staleness_inputs: []
---

# Consent Phishing

## Executive Summary

- Verify the Illicit Consent Grant attack is to run the Get-AzureADPSPermissions.ps1 script , which dumps all the OAuth consent grants and OAuth apps for all users in your tenancy into one .csv file. [src:microsoft-consent-phishing-d768d1edd549]
- You can revoke the OAuth consent grant with PowerShell by following the steps in Remove-MgOauth2PermissionGrant [src:microsoft-consent-phishing-d768d1edd549]
- Microsoft Defender for Cloud Apps has tools to detect, investigate, and remediate your OAuth apps. [src:microsoft-consent-phishing-d768d1edd549]
- The attacker then uses a phishing attack or injects illicit code into a trusted website to trick users into granting the app consent to access their data. [src:microsoft-consent-phishing-d768d1edd549]
- Consider to implement an inventory and monitoring of OAuth apps and permissions even if you configure the consent approval flow in your organization. [src:src-1bfe6c016e5f-e374df8bdece]

## Tradecraft

- Enforcement of MFA and Conditional Access is also not effective because of the interaction model of the application. [src:src-1bfe6c016e5f-e374df8bdece]

## Detection Opportunities

- In the ClientDisplayName column (column C) look for apps that seem suspicious. [src:microsoft-consent-phishing-d768d1edd549]
- They should be able to see all the apps with access, view details about them (including the scope of access), and be able to revoke privileges to suspicious or illicit apps. [src:microsoft-consent-phishing-d768d1edd549]
- MCAS is the most powerful tool for review of risky OAuth apps and in combination with alerting and global investigation by Azure Sentinel a recommended option. [src:src-1bfe6c016e5f-e374df8bdece]
- MCAS for risk detection and inventory management of your (OAuth) apps is required and has great features. [src:src-1bfe6c016e5f-e374df8bdece]
- Microsoft Cloud App Security (MCAS) is detecting risky OAuth Apps and allows to get insights of app permissions in the portal. [src:src-1bfe6c016e5f-e374df8bdece]

### KQL

```kql
union AADNonInteractiveUserSignInLogs, SigninLogs
| where status ["errorCode"] == "50126"
```
Source: [src:src-b431cbb93746-9fcf52129b04]

## Response Checklist

- In the Permission column (column F), review the permissions that each delegated application has to content. [src:microsoft-consent-phishing-d768d1edd549]
- Look for "Read" and "Write" permission or "All" permission, and review these permissions carefully, because they might not be appropriate. [src:microsoft-consent-phishing-d768d1edd549]
- You can revoke the Service App Role Assignment with PowerShell by following the steps in Remove-MgServicePrincipalAppRoleAssignment . [src:microsoft-consent-phishing-d768d1edd549]
- * Microsoft recommends that you use roles with the fewest permissions. [src:microsoft-consent-phishing-d768d1edd549]
- Azure AD portal supports you to review the granted permission of an app. [src:src-1bfe6c016e5f-e374df8bdece]
- By now every organization should review their settings and methods to detect, remediate and mitigate these attacks. [src:src-1bfe6c016e5f-e374df8bdece]

## Tooling And Commands

- .\Get-AzureADPSPermissions.ps1 | Export-csv -Path "Permissions.csv" -NoTypeInformation [src:microsoft-consent-phishing-d768d1edd549]
- Download or copy the Get-AzureADPSPermissions.ps1 script from GitHub to a folder that's easy to find and remember. [src:microsoft-consent-phishing-d768d1edd549]
- Open an elevated PowerShell session as an administrator in the folder where you saved the script. [src:microsoft-consent-phishing-d768d1edd549]
- Connect to your directory using the Connect-MgGraph cmdlet. [src:microsoft-consent-phishing-d768d1edd549]
- You can revoke the OAuth consent grant and Service App Role Assigment with the PowerShell cmdlets (Remove-AzureADOAuth2PermissionGrant and Remove-AzureADServiceAppRoleAssignment) which are already described in Option 1. [src:src-1bfe6c016e5f-e374df8bdece]

## Source Notes

- `microsoft-consent-phishing-d768d1edd549`: Consent phishing guidance for Microsoft cloud apps [src:microsoft-consent-phishing-d768d1edd549]
- `src-1bfe6c016e5f-e374df8bdece`: Detection and Mitigation of Illicit Consent Grant Attacks in Azure AD - Thomas Naunheim [src:src-1bfe6c016e5f-e374df8bdece]
- `src-b431cbb93746-9fcf52129b04`: 3 Recent OAuth TTPs + How to Detect Them with Entra ID Logs - Wiz [src:src-b431cbb93746-9fcf52129b04]
