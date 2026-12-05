// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

interface IVault {
    function deposit() external payable;
    function withdraw() external;
}

contract VulnerableVault is IVault {
    mapping(address => uint256) public balances;

    function deposit() external payable override {
        require(msg.value > 0, "zero deposit");
        balances[msg.sender] += msg.value;
    }

    function withdraw() external override {
        uint256 amount = balances[msg.sender];
        require(amount > 0, "no balance");

        // Deliberately vulnerable: external call occurs before state update.
        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "transfer failed");
        balances[msg.sender] = 0;
    }
}

contract PatchedVault is IVault {
    mapping(address => uint256) public balances;

    function deposit() external payable override {
        require(msg.value > 0, "zero deposit");
        balances[msg.sender] += msg.value;
    }

    function withdraw() external override {
        uint256 amount = balances[msg.sender];
        require(amount > 0, "no balance");

        // Checks-effects-interactions: clear state before the external call.
        balances[msg.sender] = 0;
        (bool success, ) = msg.sender.call{value: amount}("");
        require(success, "transfer failed");
    }
}

contract ReentrantActor {
    IVault public immutable vault;
    bool private reentered;

    constructor(IVault vault_) {
        vault = vault_;
    }

    function attack() external payable {
        vault.deposit{value: msg.value}();
        vault.withdraw();
    }

    receive() external payable {
        if (!reentered && address(vault).balance >= 1 ether) {
            reentered = true;
            try vault.withdraw() {} catch {}
        }
    }
}
