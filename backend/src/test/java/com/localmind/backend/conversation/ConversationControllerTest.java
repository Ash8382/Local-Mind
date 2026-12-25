package com.localmind.backend.conversation;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.inOrder;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.when;

import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.mockito.InOrder;
import org.springframework.web.server.ResponseStatusException;

class ConversationControllerTest {

    private final ConversationRepository conversations =
            mock(ConversationRepository.class);
    private final MessageRepository messages = mock(MessageRepository.class);
    private final MessageSourceRepository sources =
            mock(MessageSourceRepository.class);
    private final ConversationController controller =
            new ConversationController(conversations, messages, sources);

    @Test
    void saveTurnPersistsUserThenAssistantWithRankedSources() {
        UUID convId = UUID.randomUUID();
        Conversation conv = new Conversation(UUID.randomUUID(), "t");
        when(conversations.findById(convId)).thenReturn(Optional.of(conv));
        when(messages.save(any(Message.class)))
                .thenAnswer(inv -> inv.getArgument(0));

        UUID chunk1 = UUID.randomUUID();
        UUID chunk2 = UUID.randomUUID();
        controller.saveTurn(convId, new ConversationController.TurnRequest(
                "q?", "a.",
                List.of(
                        new ConversationController.SourceRef(chunk1, 0.9),
                        new ConversationController.SourceRef(chunk2, 0.7))));

        InOrder order = inOrder(messages, sources);
        order.verify(messages, times(2)).save(any(Message.class));
        order.verify(sources)
                .save(org.mockito.ArgumentMatchers.argThat(
                        s -> s.getChunkId().equals(chunk1) && s.getRank() == 0));
        order.verify(sources)
                .save(org.mockito.ArgumentMatchers.argThat(
                        s -> s.getChunkId().equals(chunk2) && s.getRank() == 1));
    }

    @Test
    void saveTurnWithoutSourcesSavesOnlyMessages() {
        UUID convId = UUID.randomUUID();
        when(conversations.findById(convId))
                .thenReturn(Optional.of(new Conversation(UUID.randomUUID(), null)));
        when(messages.save(any(Message.class)))
                .thenAnswer(inv -> inv.getArgument(0));

        controller.saveTurn(convId, new ConversationController.TurnRequest(
                "q?", "a.", null));

        InOrder order = inOrder(messages, sources);
        order.verify(messages, times(2)).save(any(Message.class));
        order.verifyNoMoreInteractions();
    }

    @Test
    void saveTurnOnMissingConversationThrows404() {
        UUID convId = UUID.randomUUID();
        when(conversations.findById(convId)).thenReturn(Optional.empty());

        assertThatThrownBy(() -> controller.saveTurn(convId,
                        new ConversationController.TurnRequest("q?", "a.", null)))
                .isInstanceOf(ResponseStatusException.class)
                .extracting(e -> ((ResponseStatusException) e).getStatusCode().value())
                .isEqualTo(404);
    }

    @Test
    void renameUpdatesTitle() {
        UUID convId = UUID.randomUUID();
        Conversation conv = new Conversation(UUID.randomUUID(), "old");
        when(conversations.findById(convId)).thenReturn(Optional.of(conv));
        when(conversations.save(any(Conversation.class)))
                .thenAnswer(inv -> inv.getArgument(0));

        var res = controller.rename(
                convId, new ConversationController.RenameRequest("new title"));

        assertThat(res.getTitle()).isEqualTo("new title");
    }

    @Test
    void deleteRemovesExistingConversation() {
        UUID convId = UUID.randomUUID();
        Conversation conv = new Conversation(UUID.randomUUID(), "t");
        when(conversations.findById(convId)).thenReturn(Optional.of(conv));

        controller.delete(convId);

        org.mockito.Mockito.verify(conversations).delete(conv);
    }

    @Test
    void deleteOnMissingConversationThrows404() {
        UUID convId = UUID.randomUUID();
        when(conversations.findById(convId)).thenReturn(Optional.empty());

        assertThatThrownBy(() -> controller.delete(convId))
                .isInstanceOf(ResponseStatusException.class)
                .extracting(e -> ((ResponseStatusException) e).getStatusCode().value())
                .isEqualTo(404);
    }

    @Test
    void messagesJoinsSourceDetails() {
        UUID convId = UUID.randomUUID();
        when(conversations.findById(convId))
                .thenReturn(Optional.of(new Conversation(UUID.randomUUID(), "t")));

        Message msg = new Message(convId, "assistant", "answer");
        when(messages.findByConversationIdOrderByCreatedAtAsc(convId))
                .thenReturn(List.of(msg));

        MessageSourceRepository.SourceDetail detail =
                mock(MessageSourceRepository.SourceDetail.class);
        UUID chunkId = UUID.randomUUID();
        UUID documentId = UUID.randomUUID();
        when(detail.getChunkId()).thenReturn(chunkId);
        when(detail.getDocumentId()).thenReturn(documentId);
        when(detail.getFileName()).thenReturn("auth.md");
        when(detail.getPath()).thenReturn("/docs/auth.md");
        when(detail.getPageNumber()).thenReturn(3);
        when(detail.getScore()).thenReturn(0.85);
        when(sources.findSourceDetails(msg.getId())).thenReturn(List.of(detail));

        var views = controller.messages(convId);

        assertThat(views).hasSize(1);
        var src = views.get(0).sources().get(0);
        assertThat(src.chunkId()).isEqualTo(chunkId);
        assertThat(src.documentId()).isEqualTo(documentId);
        assertThat(src.fileName()).isEqualTo("auth.md");
        assertThat(src.path()).isEqualTo("/docs/auth.md");
        assertThat(src.pageNumber()).isEqualTo(3);
    }
}
