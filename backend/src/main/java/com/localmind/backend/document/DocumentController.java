package com.localmind.backend.document;

import java.util.List;
import java.util.UUID;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/documents")
public class DocumentController {

    private final IndexedDocumentRepository documents;

    public DocumentController(IndexedDocumentRepository documents) {
        this.documents = documents;
    }

    @GetMapping
    public List<IndexedDocument> list(
            @RequestParam UUID workspaceId,
            @RequestParam(required = false) String status) {
        if (status != null) {
            return documents.findByWorkspaceIdAndStatus(workspaceId, status);
        }
        return documents.findByWorkspaceId(workspaceId);
    }
}
