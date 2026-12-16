| Step | Signer | OK | Gas wanted | Gas used | Fee offered (ugnot) | Storage (bytes) | Deployer/signer balance change (ugnot) |
|---|---|---|---|---|---|---|---|
| 01-addpkg-mathx | rh-dev | yes | 14000000 | 11380808 | 17500 |  | -17500 |
| 02-addpkg-oracle | rh-dev | yes | 19000000 | 15644813 | 23750 |  | -23750 |
| 03-addpkg-protocol-staged | rh-dev | yes | 155000000 | 128958806 | 193750 |  | -193750 |
| 04-enable-protocol-before-deps | rh-approver | no (refused in simulation, nothing charged) | 200000000 | 9440851 | 250000 |  | 0 |
| 05-enable-mathx | rh-approver | yes | 20000000 | 5430331 | 25000 | 12831 | -1283100 |
| 06-enable-oracle | rh-approver | yes | 20000000 | 5811624 | 25000 | 11504 | -1150400 |
| 07-enable-protocol | rh-approver | yes | 200000000 | 35155254 | 250000 | 127180 | -12718000 |
| 08-fund-too-little-gas-rh-att1 | rh-dev | no (refused in simulation, nothing charged) | 1000000 | 1237876 | 1250 |  | 0 |
| 09-fund-too-little-gas-rh-att2 | rh-dev | no (refused in simulation, nothing charged) | 1000000 | 1237876 | 1250 |  | 0 |
| 10-fund-too-little-gas-rh-att3 | rh-dev | no (refused in simulation, nothing charged) | 1000000 | 1237876 | 1250 |  | 0 |
| 11-fund-rh-att1 | rh-dev | yes | 1500000 | 1237866 | 1875 |  | -1501875 |
| 12-fund-rh-att2 | rh-dev | yes | 1500000 | 1237866 | 1875 |  | -1501875 |
| 13-fund-rh-att3 | rh-dev | yes | 1500000 | 1237866 | 1875 |  | -1501875 |
| 14-oracle-first-post-att1 | rh-att1 | yes | 3000000 | 2456111 | 3750 | 17 | -5450 |
| 15-oracle-first-post-att2 | rh-att2 | yes | 3000000 | 2456766 | 3750 | 2 | -3950 |
| 16-oracle-first-post-att3 | rh-att3 | yes | 3000000 | 2457121 | 3750 | 2 | -3950 |
| 17-oracle-overwrite-att1 | rh-att1 | yes | 3000000 | 2148232 | 3750 |  | -3750 |
| 18-oracle-overwrite-att2 | rh-att2 | yes | 3000000 | 2148550 | 3750 |  | -3750 |
| 19-oracle-overwrite-att3 | rh-att3 | yes | 3000000 | 2148868 | 3750 |  | -3750 |
| 20-open-trove-borrower2 | rh-borrower2 | yes | 30000000 | 14770671 | 37500 | 10165 | -101054000 |
