package com.localmind.backend.document;

import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface IndexedDocumentRepository extends JpaRepository<IndexedDocument, UUID> {

    @Query("""
            SELECT d FROM IndexedDocument d
            WHERE d.folderId IN (
                SELECT f.id FROM IndexedFolder f WHERE f.workspaceId = :workspaceId)
            ORDER BY d.updatedAt DESC
            """)
    List<IndexedDocument> findByWorkspaceId(@Param("workspaceId") UUID workspaceId);

    @Query("""
            SELECT d FROM IndexedDocument d
            WHERE d.folderId IN (
                SELECT f.id FROM IndexedFolder f WHERE f.workspaceId = :workspaceId)
              AND d.status = :status
            ORDER BY d.updatedAt DESC
            """)
    List<IndexedDocument> findByWorkspaceIdAndStatus(
            @Param("workspaceId") UUID workspaceId, @Param("status") String status);
}
