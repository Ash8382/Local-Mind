package com.localmind.backend.conversation;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.OffsetDateTime;
import java.util.UUID;

@Entity
@Table(name = "messages")
public class Message {

    @Id
    private UUID id;

    @Column(name = "conversation_id", nullable = false)
    private UUID conversationId;

    @Column(nullable = false)
    private String role;  // user | assistant

    @Column(nullable = false, columnDefinition = "text")
    private String content;

    @Column(name = "created_at")
    private OffsetDateTime createdAt;

    protected Message() {}

    public Message(UUID conversationId, String role, String content) {
        this.id = UUID.randomUUID();
        this.conversationId = conversationId;
        this.role = role;
        this.content = content;
        this.createdAt = OffsetDateTime.now();
    }

    public UUID getId() { return id; }
    public String getRole() { return role; }
    public String getContent() { return content; }
    public OffsetDateTime getCreatedAt() { return createdAt; }
}
