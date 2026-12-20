package com.localmind.backend.auth;

import com.localmind.backend.user.User;
import com.localmind.backend.user.UserRepository;
import com.localmind.backend.workspace.Workspace;
import com.localmind.backend.workspace.WorkspaceRepository;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/api/auth")
public class AuthController {

    private final UserRepository users;
    private final WorkspaceRepository workspaces;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;

    public AuthController(
            UserRepository users,
            WorkspaceRepository workspaces,
            PasswordEncoder passwordEncoder,
            JwtService jwtService) {
        this.users = users;
        this.workspaces = workspaces;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
    }

    public record SignupRequest(
            @NotBlank @Email String email,
            @NotBlank @Size(min = 8) String password,
            String name) {}

    public record LoginRequest(@NotBlank String email, @NotBlank String password) {}

    public record AuthResponse(String token, UUID userId, UUID workspaceId) {}

    @PostMapping("/signup")
    public AuthResponse signup(@Valid @RequestBody SignupRequest req) {
        if (users.findByEmail(req.email()).isPresent()) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "email already registered");
        }
        User user = users.save(
                new User(req.email(), passwordEncoder.encode(req.password()), req.name()));
        Workspace workspace = workspaces.save(new Workspace(user.getId(), "default"));
        return new AuthResponse(
                jwtService.issue(user.getId(), user.getEmail()), user.getId(), workspace.getId());
    }

    @PostMapping("/login")
    public AuthResponse login(@Valid @RequestBody LoginRequest req) {
        User user = users.findByEmail(req.email())
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.UNAUTHORIZED, "invalid credentials"));
        if (!passwordEncoder.matches(req.password(), user.getPasswordHash())) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "invalid credentials");
        }
        UUID workspaceId = workspaces.findByUserId(user.getId()).stream()
                .findFirst()
                .map(Workspace::getId)
                .orElse(null);
        return new AuthResponse(
                jwtService.issue(user.getId(), user.getEmail()), user.getId(), workspaceId);
    }
}
