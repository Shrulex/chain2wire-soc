# Real reference input sources

This manifest identifies small upstream reference artifacts used to test parser interoperability. They are not the project's training dataset, are not used to fit a model, and do not establish maliciousness or detection performance.

| Input | Source and pinned identity | Use and limits |
|---|---|---|
| Windows Security Event 4625 XML | Microsoft Learn, “4625(F): An account failed to log on.” The test uses the Event XML shown in the official example. | Parser contract only. This is a documentation example, not a collected organizational security log or a labeled dataset. |
| Zeek DNS PCAP | Repository: zeek/zeek. Commit: 4e17f0215c79029b28318e5f56f12630d4170fdf. Path: testing/btest/Traces/dns/tm1t.pcap. Size: 547 bytes. Git blob identity: 2ba0b1aaa45152df0c4a12aafdbffdeadc434079. | Downloaded by a dedicated CI workflow from the pinned upstream commit; raw binary is not redistributed in this repository. Zeek's source index says it was captured with tcpdump while making DNS requests from a Docker instance and is used for documentation examples. It is a small controlled capture, not representative enterprise traffic. |

## Provenance and handling

- Microsoft Event XML reference: https://learn.microsoft.com/windows/security/threat-protection/auditing/event-4625
- Zeek upstream trace index at pinned commit: https://github.com/zeek/zeek/blob/4e17f0215c79029b28318e5f56f12630d4170fdf/testing/btest/Traces/README
- Zeek trace file at pinned commit: https://github.com/zeek/zeek/blob/4e17f0215c79029b28318e5f56f12630d4170fdf/testing/btest/Traces/dns/tm1t.pcap
- CI validates the Git blob object identity before parsing the PCAP; it fails closed if upstream bytes differ.
- Only normalized flow counts, packet counts and protocol names are retained in the test report. Packet payloads and endpoint identifiers are not uploaded as CI artifacts.
- The trace is used only to prove that the PCAP adapter can parse a genuine upstream capture. It is not considered a representative benign baseline, a malicious example, a labeled dataset, or a scientific evaluation sample.
- No raw capture is committed to this repository, and no data is sent to a third-party API.
