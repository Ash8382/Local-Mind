package com.localmind.backend.conversation;

import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface MessageSourceRepository extends JpaRepository<MessageSource, UUID> {
    List<MessageSource> findByMessageIdOrderByRankAsc(UUID messageId);

    /** Source rows joined with their document for display (name, page, path). */
    @Query(value = """
            SELECT ms.chunk_id, ms.score, c.document_id, d.file_name, d.path, c.page_number
            FROM message_sources ms
            JOIN document_chunks c ON c.id = ms.chunk_id
            JOIN documents d ON d.id = c.document_id
            WHERE ms.message_id = :messageId
            ORDER BY ms.rank
            """, nativeQuery = true)
    List<SourceDetail> findSourceDetails(@Param("messageId") UUID messageId);

    interface SourceDetail {
        UUID getChunkId();
        Double getScore();
        UUID getDocumentId();
        String getFileName();
        String getPath();
        Integer getPageNumber();
    }
}
