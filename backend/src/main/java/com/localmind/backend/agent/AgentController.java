package com.localmind.backend.agent;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.validation.constraints.NotBlank;
import java.io.IOException;
import java.util.Map;
import org.springframework.http.HttpMethod;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/agent")
public class AgentController {

    private final AgentClient agent;

    public AgentController(AgentClient agent) {
        this.agent = agent;
    }

    @GetMapping("/status")
    public Map<String, Object> status() {
        return Map.of("connected", agent.isHealthy());
    }

    @GetMapping("/indexing-status")
    public Object indexingStatus() {
        return agent.indexingStatus();
    }

    public record QueryRequest(@NotBlank String workspaceId, @NotBlank String question) {}

    @PostMapping("/query")
    public Object query(@RequestBody QueryRequest req) {
        return agent.query(req.workspaceId(), req.question());
    }

    /**
     * Transparent passthrough for every other agent endpoint (folders,
     * documents, indexing, health detail, SSE streams). JWT-protected so
     * the agent's shared secret stays server-side.
     */
    @RequestMapping("/proxy/**")
    public void proxy(
            HttpMethod method,
            HttpServletRequest req,
            @RequestBody(required = false) byte[] body,
            HttpServletResponse res)
            throws IOException {
        String path = req.getRequestURI()
                .substring("/api/agent/proxy".length());
        if (req.getQueryString() != null) {
            path += "?" + req.getQueryString();
        }
        agent.forward(method, path, req.getContentType(), body, res);
    }
}
