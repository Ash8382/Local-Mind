package com.localmind.backend.agent;

import java.util.List;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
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
        // The agent is HTTP/1.1-only (h11); the default JDK client negotiates
        // HTTP/2 upgrade, which drops the request body.
        this.http = RestClient.builder()
                .baseUrl(agentUrl)
                .requestFactory(new SimpleClientHttpRequestFactory())
                .build();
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

    /**
     * Transparent passthrough: forwards any method/path/body to the agent
     * and copies status, content type and body back to the response. Works
     * for JSON endpoints and SSE streams uniformly.
     */
    public void forward(
            HttpMethod method,
            String path,
            String requestContentType,
            byte[] body,
            jakarta.servlet.http.HttpServletResponse res)
            throws java.io.IOException {
        var spec = http.method(method)
                .uri(path)
                .header("Authorization", "Bearer " + token);
        if (body != null && body.length > 0) {
            spec = spec.body(body);
            if (requestContentType != null) {
                spec = spec.header(HttpHeaders.CONTENT_TYPE, requestContentType);
            }
        }
        spec.exchange((req, agentRes) -> {
            res.setStatus(agentRes.getStatusCode().value());
            String contentType = agentRes.getHeaders()
                    .getFirst(HttpHeaders.CONTENT_TYPE);
            if (contentType != null) {
                res.setContentType(contentType);
            }
            agentRes.getBody().transferTo(res.getOutputStream());
            res.flushBuffer();
            return null;
        });
    }
}
