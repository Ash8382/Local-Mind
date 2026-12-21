package com.localmind.backend.auth;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.localmind.backend.user.User;
import com.localmind.backend.user.UserRepository;
import com.localmind.backend.workspace.Workspace;
import com.localmind.backend.workspace.WorkspaceRepository;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.web.server.ResponseStatusException;

class AuthControllerTest {

    private static final String SECRET =
            "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";

    private final UserRepository users = mock(UserRepository.class);
    private final WorkspaceRepository workspaces = mock(WorkspaceRepository.class);
    private final BCryptPasswordEncoder encoder = new BCryptPasswordEncoder();
    private final JwtService jwt = new JwtService(SECRET, 60);
    private final AuthController controller =
            new AuthController(users, workspaces, encoder, jwt);

    @BeforeEach
    void passThroughSaves() {
        when(users.save(any(User.class))).thenAnswer(inv -> inv.getArgument(0));
        when(workspaces.save(any(Workspace.class)))
                .thenAnswer(inv -> inv.getArgument(0));
    }

    @Test
    void signupCreatesWorkspaceAndReturnsToken() {
        when(users.findByEmail("a@b.com")).thenReturn(Optional.empty());

        var res = controller.signup(
                new AuthController.SignupRequest("a@b.com", "password123", "A"));

        assertThat(res.token()).isNotBlank();
        assertThat(jwt.parseUserId(res.token())).isEqualTo(res.userId());
        assertThat(res.workspaceId()).isNotNull();
        verify(workspaces).save(any(Workspace.class));
    }

    @Test
    void signupRejectsDuplicateEmail() {
        when(users.findByEmail("a@b.com"))
                .thenReturn(Optional.of(new User("a@b.com", "hash", "A")));

        assertThatThrownBy(() -> controller.signup(
                        new AuthController.SignupRequest("a@b.com", "password123", null)))
                .isInstanceOf(ResponseStatusException.class);
        verify(workspaces, never()).save(any());
    }

    @Test
    void loginReturnsTokenForValidCredentials() {
        User user = new User("a@b.com", encoder.encode("password123"), "A");
        UUID wsId = UUID.randomUUID();
        Workspace ws = new Workspace(user.getId(), "default");
        when(users.findByEmail("a@b.com")).thenReturn(Optional.of(user));
        when(workspaces.findByUserId(user.getId())).thenReturn(List.of(ws));

        var res = controller.login(
                new AuthController.LoginRequest("a@b.com", "password123"));

        assertThat(jwt.parseUserId(res.token())).isEqualTo(res.userId());
    }

    @Test
    void loginRejectsWrongPassword() {
        User user = new User("a@b.com", encoder.encode("password123"), "A");
        when(users.findByEmail("a@b.com")).thenReturn(Optional.of(user));

        assertThatThrownBy(() -> controller.login(
                        new AuthController.LoginRequest("a@b.com", "wrong-password")))
                .isInstanceOf(ResponseStatusException.class);
    }

    @Test
    void loginRejectsUnknownEmail() {
        when(users.findByEmail("nope@b.com")).thenReturn(Optional.empty());

        assertThatThrownBy(() -> controller.login(
                        new AuthController.LoginRequest("nope@b.com", "password123")))
                .isInstanceOf(ResponseStatusException.class);
    }
}
