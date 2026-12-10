// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

import "../src/VaultFixtures.sol";

interface Vm {
    function deal(address account, uint256 newBalance) external;
}

contract VaultInvariantTest {
    Vm private constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    address private constant CONSOLE2 =
        address(0x000000000000000000636F6e736F6c652e6c6f67);

    function _logInvariant(uint256 beforeValue, uint256 afterValue) internal view {
        (bool success, ) = CONSOLE2.staticcall(
            abi.encodeWithSignature(
                "log(string,uint256,uint256)",
                "CHAIN2WIRE_INVARIANT:unauthorized_owner_balance",
                beforeValue,
                afterValue
            )
        );
        require(success, "Foundry console log failed");
    }

    function testVulnerableVaultAttackScenario() external {
        vm.deal(address(this), 3 ether);
        VulnerableVault vault = new VulnerableVault();
        vault.deposit{value: 2 ether}();

        ReentrantActor attacker = new ReentrantActor(IVault(address(vault)));
        uint256 ownerBalanceBeforeAttack = address(vault).balance;
        try attacker.attack{value: 1 ether}() {} catch {}
        uint256 ownerBalanceAfterAttack = address(vault).balance;

        _logInvariant(ownerBalanceBeforeAttack, ownerBalanceAfterAttack);
    }

    function testPatchedVaultAttackScenario() external {
        vm.deal(address(this), 3 ether);
        PatchedVault vault = new PatchedVault();
        vault.deposit{value: 2 ether}();

        ReentrantActor attacker = new ReentrantActor(IVault(address(vault)));
        uint256 ownerBalanceBeforeAttack = address(vault).balance;
        try attacker.attack{value: 1 ether}() {} catch {}
        uint256 ownerBalanceAfterAttack = address(vault).balance;

        console2.log(
            "CHAIN2WIRE_INVARIANT:unauthorized_owner_balance",
            ownerBalanceBeforeAttack,
            ownerBalanceAfterAttack
        );
    }
}
