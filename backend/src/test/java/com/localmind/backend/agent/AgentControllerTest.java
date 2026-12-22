package com.localmind.backend.agent;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;

import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;

class AgentControllerTest {

    private final AgentClient agent = mock(AgentClient.class);
    private final AgentController controller = new AgentController(agent);

    @Test
    void queryStreamReturnsEventStreamAndDelegatesToClient() throws Exception {
        byte[] sse = "event: token\ndata: {\"text\":\"hi\"}\n\n"
                .getBytes(StandardCharsets.UTF_8);
        doAnswer(inv -> {
                    ((java.io.OutputStream) inv.getArgument(3)).write(sse);
                    return null;
                })
                .when(agent)
                .queryStream(anyString(), anyString(), anyList(), any());

        var res = controller.queryStream(new AgentController.StreamRequest(
                "ws-1", "q?", List.of(Map.of("role", "user", "content", "prev"))));

        assertThat(res.getHeaders().getContentType())
                .isEqualTo(MediaType.TEXT_EVENT_STREAM);

        ByteArrayOutputStream out = new ByteArrayOutputStream();
        res.getBody().writeTo(out);
        assertThat(out.toString(StandardCharsets.UTF_8))
                .isEqualTo(new String(sse, StandardCharsets.UTF_8));
        verify(agent).queryStream(
                eq("ws-1"), eq("q?"),
                eq(List.of(Map.of("role", "user", "content", "prev"))),
                any());
    }
}
