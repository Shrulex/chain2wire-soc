rule Chain2Wire_Test_Fixture_Marker : synthetic test_only
{
    meta:
        description = "Synthetic marker used only to verify the YARA scanner pipeline"
        severity = "info"
        confidence = "test"
        test_only = true

    strings:
        $marker = "CHAIN2WIRE_YARA_TEST_FIXTURE_2026" ascii wide

    condition:
        $marker
}

rule Chain2Wire_Suspicious_PowerShell_Encoded_Content : windows powershell heuristic
{
    meta:
        description = "Low-confidence heuristic for co-occurring PowerShell encoding markers"
        severity = "medium"
        confidence = "low"
        test_only = false

    strings:
        $shell = "powershell" nocase ascii wide
        $encoded = "-EncodedCommand" nocase ascii wide
        $decode = "FromBase64String" nocase ascii wide

    condition:
        2 of ($shell, $encoded, $decode)
}
