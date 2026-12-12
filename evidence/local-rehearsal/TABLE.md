| Step | Signer | OK | Gas used / wanted | Storage bytes | Storage charge, GNOT | Fee offered, GNOT | Who paid storage |
|---|---|---|---:|---:|---:|---:|---|
| 01-addpkg-mathx | rh-dev | yes | 11,380,901 / 20,000,000 | — | 0 | 0.025000 | — |
| 02-enable-mathx | rh-approver | yes | 5,430,362 / 20,000,000 | 12,831 | 1.283100 | 0.025000 | creator rh-dev (deducted at enable) |
| 03-addpkg-oracle | rh-dev | yes | 15,644,906 / 20,000,000 | — | 0 | 0.025000 | — |
| 04-enable-oracle | rh-approver | yes | 5,811,669 / 20,000,000 | 11,504 | 1.150400 | 0.025000 | creator rh-dev (deducted at enable) |
| 05-addpkg-protocol-as-committed | rh-dev | no (refused in simulation, no fee) | 125,724,877 / 200,000,000 | — | 0 | 0.250000 | — |
| 06-addpkg-protocol-staged | rh-dev | yes | 128,958,916 / 200,000,000 | — | 0 | 0.250000 | — |
| 07-enable-protocol | rh-approver | yes | 35,154,089 / 200,000,000 | 127,180 | 12.718000 | 0.250000 | creator rh-dev (deducted at enable) |
| 08-oracle-first-post-att1 | rh-att1 | yes | 2,455,761 / 20,000,000 | 17 | 0.001700 | 0.025000 | rh-att1 |
| 09-oracle-first-post-att2 | rh-att2 | yes | 2,456,416 / 20,000,000 | 2 | 0.000200 | 0.025000 | rh-att2 |
| 10-oracle-first-post-att3 | rh-att3 | yes | 2,456,771 / 20,000,000 | 2 | 0.000200 | 0.025000 | rh-att3 |
| failed-1gnot-cap-11-open-trove | rh-dev | no (refused in simulation, no fee) | 14,459,299 / 30,000,000 | — | 0 | 0.037500 | — |
| failed-1gnot-cap-12-add-coll | rh-dev | no (refused in simulation, no fee) | 4,501,770 / 30,000,000 | — | 0 | 0.037500 | — |
| failed-1gnot-cap-13-sp-deposit | rh-dev | no (refused in simulation, no fee) | 5,476,662 / 30,000,000 | — | 0 | 0.037500 | — |
| failed-1gnot-cap-14-savings-deposit | rh-dev | no (refused in simulation, no fee) | 5,482,102 / 30,000,000 | — | 0 | 0.037500 | — |
| failed-1gnot-cap-15-savings-withdraw | rh-dev | no (refused in simulation, no fee) | 2,601,568 / 30,000,000 | — | 0 | 0.037500 | — |
| failed-1gnot-cap-16-redeem | rh-dev | no (refused in simulation, no fee) | 5,822,771 / 30,000,000 | — | 0 | 0.037500 | — |
| 11-open-trove | rh-dev | yes | 14,768,655 / 30,000,000 | 10,165 | 1.016500 | 0.037500 | rh-dev |
| 12-add-coll | rh-dev | yes | 10,211,037 / 30,000,000 | — | 0 | 0.037500 | — |
| 13-sp-deposit | rh-dev | yes | 11,503,874 / 30,000,000 | 4,095 | 0.409500 | 0.037500 | rh-dev |
| 14-savings-deposit | rh-dev | yes | 11,145,312 / 30,000,000 | 1,053 | 0.105300 | 0.037500 | rh-dev |
| 15-savings-withdraw | rh-dev | yes | 11,132,531 / 30,000,000 | -1,035 | refund 0.103500 | 0.037500 | — |
| 16-redeem | rh-dev | yes | 18,425,274 / 30,000,000 | 1,445 | 0.144500 | 0.037500 | rh-dev |
| 17-open-trove-borrower2 | rh-borrower2 | yes | 16,791,602 / 30,000,000 | 10,059 | 1.005900 | 0.037500 | rh-borrower2 |
| 18-oracle-overwrite-att1 | rh-att1 | yes | 2,147,865 / 20,000,000 | — | 0 | 0.025000 | — |
| 19-oracle-overwrite-att2 | rh-att2 | yes | 2,148,183 / 20,000,000 | — | 0 | 0.025000 | — |
| 20-oracle-overwrite-att3 | rh-att3 | yes | 2,148,515 / 20,000,000 | — | 0 | 0.025000 | — |
| 21-liquidate-borrower2 | rh-liquidator | yes | 21,796,486 / 30,000,000 | -7,947 | refund 0.794700 | 0.037500 | — |
| 22-claim-sp-gains | rh-dev | yes | 9,367,678 / 30,000,000 | -2,016 | refund 0.201600 | 0.037500 | — |
