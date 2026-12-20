package com.localmind.backend.document;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.OffsetDateTime;
import java.util.UUID;

@Entity
@Table(name = "documents")
public class IndexedDocument {

    @Id
    private UUID id;

    @Column(name = "folder_id", nullable = false)
    private UUID folderId;

    @Column(nullable = false)
    private String path;

    @Column(name = "file_name", nullable = false)
    private String fileName;

    @Column(nullable = false)
    private String extension;

    @Column(name = "size_bytes")
    private long sizeBytes;

    @Column(name = "content_hash")
    private String contentHash;

    @Column(name = "modified_at")
    private OffsetDateTime modifiedAt;

    private String status;

    @Column(name = "error_message")
    private String errorMessage;

    @Column(name = "updated_at")
    private OffsetDateTime updatedAt;

    protected IndexedDocument() {}

    public UUID getId() { return id; }
    public UUID getFolderId() { return folderId; }
    public String getPath() { return path; }
    public String getFileName() { return fileName; }
    public String getExtension() { return extension; }
    public long getSizeBytes() { return sizeBytes; }
    public String getStatus() { return status; }
    public String getErrorMessage() { return errorMessage; }
    public OffsetDateTime getUpdatedAt() { return updatedAt; }
}
