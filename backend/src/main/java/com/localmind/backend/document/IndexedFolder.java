package com.localmind.backend.document;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.OffsetDateTime;
import java.util.UUID;

@Entity
@Table(name = "indexed_folders")
public class IndexedFolder {

    @Id
    private UUID id;

    @Column(name = "workspace_id", nullable = false)
    private UUID workspaceId;

    @Column(nullable = false)
    private String path;

    @Column(nullable = false)
    private String status;

    @Column(name = "created_at")
    private OffsetDateTime createdAt;

    protected IndexedFolder() {}

    public UUID getId() { return id; }
    public UUID getWorkspaceId() { return workspaceId; }
    public String getPath() { return path; }
    public String getStatus() { return status; }
}
