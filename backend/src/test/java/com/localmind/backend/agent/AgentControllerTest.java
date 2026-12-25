package com.localmind.backend.agent;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;

class AgentControllerTest {

    private final AgentClient agent = mock(AgentClient.class);
    private final AgentController controller = new AgentController(agent);

    @Test
    void proxyStripsPrefixAndForwardsMethodPathBody() throws Exception {
        HttpServletRequest req = mock(HttpServletRequest.class);
        HttpServletResponse res = mock(HttpServletResponse.class);
        byte[] body = "{\"q\":1}".getBytes();
        org.mockito.Mockito.when(req.getRequestURI())
                .thenReturn("/api/agent/proxy/api/folders");
        org.mockito.Mockito.when(req.getQueryString())
                .thenReturn("purge=true");

        org.mockito.Mockito.when(req.getContentType())
                .thenReturn("application/json");

        controller.proxy(HttpMethod.DELETE, req, body, res);

        verify(agent).forward(
                eq(HttpMethod.DELETE),
                eq("/api/folders?purge=true"),
                eq("application/json"),
                eq(body),
                eq(res));
    }

    @Test
    void proxyOmitsQueryStringWhenAbsent() throws Exception {
        HttpServletRequest req = mock(HttpServletRequest.class);
        HttpServletResponse res = mock(HttpServletResponse.class);
        org.mockito.Mockito.when(req.getRequestURI())
                .thenReturn("/api/agent/proxy/api/indexing/status");
        org.mockito.Mockito.when(req.getQueryString()).thenReturn(null);

        controller.proxy(HttpMethod.GET, req, null, res);

        verify(agent).forward(
                eq(HttpMethod.GET),
                eq("/api/indexing/status"),
                any(),
                any(),
                eq(res));
    }
}
