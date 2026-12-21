package com.localmind.backend.conversation;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.util.UUID;

@Entity
@Table(name = "message_sources")
public class MessageSource {

    @Id
    private UUID id;

    @Column(name = "message_id", nullable = false)
    private UUID messageId;

    @Column(name = "chunk_id", nullable = false)
    private UUID chunkId;

    private int rank;
    private Double score;

    protected MessageSource() {}

    public MessageSource(UUID messageId, UUID chunkId, int rank, Double score) {
        this.id = UUID.randomUUID();
        this.messageId = messageId;
        this.chunkId = chunkId;
        this.rank = rank;
        this.score = score;
    }

    public UUID getChunkId() { return chunkId; }
    public int getRank() { return rank; }
    public Double getScore() { return score; }
}
