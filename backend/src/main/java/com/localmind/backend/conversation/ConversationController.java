package com.localmind.backend.conversation;

import jakarta.transaction.Transactional;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import java.util.List;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/api/conversations")
public class ConversationController {

    private final ConversationRepository conversations;
    private final MessageRepository messages;
    private final MessageSourceRepository sources;

    public ConversationController(
            ConversationRepository conversations,
            MessageRepository messages,
            MessageSourceRepository sources) {
        this.conversations = conversations;
        this.messages = messages;
        this.sources = sources;
    }

    public record CreateRequest(@NotNull UUID workspaceId, String title) {}

    public record RenameRequest(@NotBlank String title) {}

    public record SourceRef(@NotNull UUID chunkId, Double score) {}

    public record SourceView(
            UUID chunkId,
            UUID documentId,
            Double score,
            String fileName,
            String path,
            Integer pageNumber) {}

    public record TurnRequest(
            @NotBlank String question,
            @NotBlank String answer,
            List<SourceRef> sources) {}

    public record MessageView(
            UUID id, String role, String content, List<SourceView> sources) {}

    @GetMapping
    public List<Conversation> list(@RequestParam UUID workspaceId) {
        return conversations.findByWorkspaceIdOrderByCreatedAtDesc(workspaceId);
    }

    @PostMapping
    public Conversation create(@Valid @RequestBody CreateRequest req) {
        return conversations.save(new Conversation(req.workspaceId(), req.title()));
    }

    @GetMapping("/{id}/messages")
    public List<MessageView> messages(@PathVariable UUID id) {
        requireConversation(id);
        return messages.findByConversationIdOrderByCreatedAtAsc(id).stream()
                .map(m -> new MessageView(
                        m.getId(),
                        m.getRole(),
                        m.getContent(),
                        sources.findSourceDetails(m.getId()).stream()
                                .map(s -> new SourceView(
                                        s.getChunkId(),
                                        s.getDocumentId(),
                                        s.getScore(),
                                        s.getFileName(),
                                        s.getPath(),
                                        s.getPageNumber()))
                                .toList()))
                .toList();
    }

    /** Persists one completed question+answer turn with its citations. */
    @PostMapping("/{id}/turn")
    @Transactional
    public void saveTurn(@PathVariable UUID id, @Valid @RequestBody TurnRequest req) {
        Conversation conv = requireConversation(id);
        messages.save(new Message(id, "user", req.question()));
        Message answer = messages.save(new Message(id, "assistant", req.answer()));

        if (req.sources() != null) {
            int rank = 0;
            for (SourceRef ref : req.sources()) {
                sources.save(new MessageSource(
                        answer.getId(), ref.chunkId(), rank++, ref.score()));
            }
        }
    }

    @PatchMapping("/{id}")
    public Conversation rename(
            @PathVariable UUID id, @Valid @RequestBody RenameRequest req) {
        Conversation conv = requireConversation(id);
        conv.setTitle(req.title());
        return conversations.save(conv);
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void delete(@PathVariable UUID id) {
        // messages and message_sources cascade from the schema FKs
        conversations.delete(requireConversation(id));
    }

    private Conversation requireConversation(UUID id) {
        return conversations.findById(id)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.NOT_FOUND, "conversation not found"));
    }
}
