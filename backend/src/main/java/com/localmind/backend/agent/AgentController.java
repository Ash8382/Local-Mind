package com.localmind.backend.agent;

import jakarta.validation.constraints.NotBlank;
import java.util.List;
import java.util.Map;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.servlet.mvc.method.annotation.StreamingResponseBody;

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

    public record StreamRequest(
            @NotBlank String workspaceId,
            @NotBlank String question,
            List<Map<String, String>> history) {}

    @PostMapping("/query/stream")
    public ResponseEntity<StreamingResponseBody> queryStream(
            @RequestBody StreamRequest req) {
        StreamingResponseBody body =
                out -> agent.queryStream(
                        req.workspaceId(), req.question(), req.history(), out);
        return ResponseEntity.ok()
                .contentType(MediaType.TEXT_EVENT_STREAM)
                .body(body);
    }
}
