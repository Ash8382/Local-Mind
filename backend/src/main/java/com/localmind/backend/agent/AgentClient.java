package com.localmind.backend.agent;

import java.util.List;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

/**
 * Thin client to the Python local agent running on the user's machine.
 * The agent binds to 127.0.0.1 and requires a shared-secret bearer token.
 */
@Component
public class AgentClient {

    private final RestClient http;
    private final String token;

    public AgentClient(
            @Value("${localmind.agent.url}") String agentUrl,
            @Value("${localmind.agent.token}") String token) {
        this.http = RestClient.builder().baseUrl(agentUrl).build();
        this.token = token;
    }

    public boolean isHealthy() {
        try {
            Map<?, ?> body = http.get()
                    .uri("/api/health")
                    .retrieve()
                    .body(Map.class);
            return body != null && "ok".equals(body.get("status"));
        } catch (Exception e) {
            return false;
        }
    }

    public Object healthDetail() {
        return http.get()
                .uri("/api/health/detail")
                .header("Authorization", "Bearer " + token)
                .retrieve()
                .body(Object.class);
    }

    public Object indexingStatus() {
        return http.get()
                .uri("/api/indexing/status")
                .header("Authorization", "Bearer " + token)
                .retrieve()
                .body(Object.class);
    }

    /** Proxies a query to the agent; returns the agent's JSON body. */
    public Object query(String workspaceId, String question) {
        return http.post()
                .uri("/api/query")
                .header("Authorization", "Bearer " + token)
                .contentType(MediaType.APPLICATION_JSON)
                .body(Map.of("workspace_id", workspaceId, "question", question))
                .retrieve()
                .body(Object.class);
    }

    /**
     * Streams the agent's SSE response into {@code out} unchanged — the
     * controller forwards it as text/event-stream to the browser.
     */
    public void queryStream(
            String workspaceId,
            String question,
            List<Map<String, String>> history,
            java.io.OutputStream out)
            throws java.io.IOException {
        http.post()
                .uri("/api/query/stream")
                .header("Authorization", "Bearer " + token)
                .contentType(MediaType.APPLICATION_JSON)
                .body(Map.of(
                        "workspace_id", workspaceId,
                        "question", question,
                        "history", history == null ? List.of() : history))
                .exchange((req, res) -> {
                    res.getBody().transferTo(out);
                    out.flush();
                    return null;
                });
    }
}
