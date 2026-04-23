// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title DomainRegistry
 * @notice On-chain DNS-like registry for domain → IP mappings
 * @dev Stores domain records with ownership, used by the resolver API
 */
contract DomainRegistry {
    struct Record {
        address owner;
        string ip;
        uint256 ttl;
        uint256 registeredAt;
        bool exists;
    }

    mapping(bytes32 => Record) private records;

    // ── Events ──────────────────────────────────────────────────────────
    event DomainRegistered(string domain, address indexed owner, string ip, uint256 ttl);
    event DomainUpdated(string domain, string newIp, uint256 newTtl);
    event DomainTransferred(string domain, address indexed oldOwner, address indexed newOwner);
    event DomainRevoked(string domain, address indexed owner);

    // ── Modifiers ───────────────────────────────────────────────────────
    modifier onlyOwner(string memory domain) {
        bytes32 node = _namehash(domain);
        require(records[node].exists, "Domain does not exist");
        require(records[node].owner == msg.sender, "Not the domain owner");
        _;
    }

    // ── Public functions ────────────────────────────────────────────────

    /**
     * @notice Register a new domain
     * @param domain  Human-readable domain string (e.g. "example.eth")
     * @param ip      IP address (or any resolution target)
     * @param ttl     Time-to-live in seconds
     */
    function registerDomain(
        string memory domain,
        string memory ip,
        uint256 ttl
    ) external {
        string memory normalized = _normalize(domain);
        bytes32 node = keccak256(abi.encodePacked(normalized));
        require(!records[node].exists, "Domain already registered");

        records[node] = Record({
            owner: msg.sender,
            ip: ip,
            ttl: ttl,
            registeredAt: block.timestamp,
            exists: true
        });

        emit DomainRegistered(normalized, msg.sender, ip, ttl);
    }

    /**
     * @notice Update IP and/or TTL of a domain you own
     */
    function updateDomain(
        string memory domain,
        string memory newIp,
        uint256 newTtl
    ) external onlyOwner(domain) {
        bytes32 node = _namehash(domain);
        records[node].ip = newIp;
        records[node].ttl = newTtl;
        emit DomainUpdated(_normalizeView(domain), newIp, newTtl);
    }

    /**
     * @notice Transfer ownership of a domain
     */
    function transferDomain(
        string memory domain,
        address newOwner
    ) external onlyOwner(domain) {
        require(newOwner != address(0), "New owner cannot be zero address");
        bytes32 node = _namehash(domain);
        address oldOwner = records[node].owner;
        records[node].owner = newOwner;
        emit DomainTransferred(_normalizeView(domain), oldOwner, newOwner);
    }

    /**
     * @notice Revoke (delete) a domain you own
     */
    function revokeDomain(string memory domain) external onlyOwner(domain) {
        bytes32 node = _namehash(domain);
        string memory norm = _normalizeView(domain);
        delete records[node];
        emit DomainRevoked(norm, msg.sender);
    }

    /**
     * @notice Look up a domain record
     * @return owner registeredAt ip ttl exists
     */
    function getRecord(string memory domain)
        external
        view
        returns (
            address owner,
            string memory ip,
            uint256 ttl,
            uint256 registeredAt,
            bool exists
        )
    {
        bytes32 node = _namehash(domain);
        Record storage r = records[node];
        return (r.owner, r.ip, r.ttl, r.registeredAt, r.exists);
    }

    // ── Internal helpers ────────────────────────────────────────────────

    /**
     * @dev Normalize then hash — used by the onlyOwner modifier
     */
    function _namehash(string memory domain) internal pure returns (bytes32) {
        return keccak256(abi.encodePacked(_normalize(domain)));
    }

    function _normalizeView(string memory domain) internal pure returns (string memory) {
        return _normalize(domain);
    }

    /**
     * @dev Normalize a domain: trim spaces, lowercase, validate chars & structure.
     *      Allowed chars: a-z 0-9 hyphen dot. Length 1..253. No leading/trailing dot.
     *      No consecutive dots.
     */
    function _normalize(string memory domain) internal pure returns (string memory) {
        bytes memory b = bytes(domain);

        // ── Trim leading/trailing spaces ────────────────────────────────
        uint256 start = 0;
        uint256 end = b.length;
        while (start < end && b[start] == 0x20) start++;
        while (end > start && b[end - 1] == 0x20) end--;

        uint256 trimmedLen = end - start;
        require(trimmedLen >= 1 && trimmedLen <= 253, "Domain length must be 1..253");

        bytes memory out = new bytes(trimmedLen);
        bool lastWasDot = false;

        for (uint256 i = 0; i < trimmedLen; i++) {
            bytes1 c = b[start + i];

            // Lowercase A-Z
            if (c >= 0x41 && c <= 0x5A) {
                c = bytes1(uint8(c) + 32);
            }

            // Allow: a-z (0x61-0x7A), 0-9 (0x30-0x39), hyphen 0x2D, dot 0x2E
            bool valid = (c >= 0x61 && c <= 0x7A)
                || (c >= 0x30 && c <= 0x39)
                || c == 0x2D
                || c == 0x2E;
            require(valid, "Invalid character in domain");

            // No consecutive dots
            if (c == 0x2E) {
                require(!lastWasDot, "Consecutive dots not allowed");
                lastWasDot = true;
            } else {
                lastWasDot = false;
            }

            out[i] = c;
        }

        // No leading or trailing dot
        require(out[0] != 0x2E, "Leading dot not allowed");
        require(out[trimmedLen - 1] != 0x2E, "Trailing dot not allowed");

        return string(out);
    }
}
