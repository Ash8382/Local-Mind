package com.localmind.backend.auth;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import io.jsonwebtoken.JwtException;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class JwtServiceTest {

    // HS256 requires a >=256-bit secret.
    private static final String SECRET =
            "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";

    private final JwtService jwt = new JwtService(SECRET, 60);

    @Test
    void issueAndParseRoundtrip() {
        UUID userId = UUID.randomUUID();
        String token = jwt.issue(userId, "u@example.com");
        assertThat(jwt.parseUserId(token)).isEqualTo(userId);
    }

    @Test
    void rejectsTokenSignedWithDifferentKey() {
        JwtService other = new JwtService(
                "f".repeat(64), 60);
        String token = other.issue(UUID.randomUUID(), "u@example.com");
        assertThatThrownBy(() -> jwt.parseUserId(token))
                .isInstanceOf(JwtException.class);
    }

    @Test
    void rejectsTamperedToken() {
        String token = jwt.issue(UUID.randomUUID(), "u@example.com");
        String tampered = token.substring(0, token.length() - 4) + "AAAA";
        assertThatThrownBy(() -> jwt.parseUserId(tampered))
                .isInstanceOf(JwtException.class);
    }
}
