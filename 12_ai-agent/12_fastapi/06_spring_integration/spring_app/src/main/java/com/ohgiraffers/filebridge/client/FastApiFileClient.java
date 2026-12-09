package com.ohgiraffers.filebridge.client;

import com.fasterxml.jackson.annotation.JsonAlias;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Service;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestClient;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.UUID;

/*
* FastAPI의 python함수를 직접 실행하지 않고 HTTP요청으로 호출한다.
* */
@Service
public class FastApiFileClient {

    private final RestClient restClient;

    public FastApiFileClient(@Value("${fastapi.url}") String baseUrl) {

        this.restClient = RestClient.builder()
                .baseUrl(baseUrl)
                .requestFactory(new SimpleClientHttpRequestFactory())
                .build();
    }

    public HealthResponse checkHealth(){
        return restClient.get()
                .uri("/health")
                .retrieve()
                .body(HealthResponse.class);
    }



    public FileInfo upload(MultipartFile file, String description) throws IOException {

        ByteArrayResource resource = new ByteArrayResource(file.getBytes()) {
            @Override
            public String getFilename() {
                return file.getOriginalFilename();
            }
        };

        HttpHeaders fileHeaders = new HttpHeaders();
        fileHeaders.setContentType(
                file.getContentType() == null
                        ? MediaType.APPLICATION_OCTET_STREAM
                        : MediaType.parseMediaType(file.getContentType())
        );

        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
        // FastAPI가 받는 이름에 맞춰 파일과 설명을 담는다.
        body.add("file", new HttpEntity<>(resource, fileHeaders));
        body.add("description", description);

        return restClient.post()
                .uri("/api/v1/files")
                .contentType(MediaType.MULTIPART_FORM_DATA)
                .body(body)
                .retrieve()
                .body(FileInfo.class);
    }

    public ResponseEntity<byte[]> download(UUID fileId) {
        return restClient.get()
                .uri("/api/v1/files/{id}/download", fileId)
                .retrieve()
                .toEntity(byte[].class);
    }

    // FastAPI의 목록을 JSON FileInfo 배열로 읽기
    public FileInfo[] listFiles() {
        return restClient.get()
                .uri("/api/v1/files")
                .retrieve()
                .body(FileInfo[].class);    // JSON을 FileInfo 객체의 배열로 읽어줘
    }

    public void delete(UUID fileId) {
        restClient.delete()
                .uri("/api/v1/files/{id}", fileId)
                .retrieve()
                .toBodilessEntity(); // 응답 본문은 없다. 응답의 상태와 헤더를 받는다
    }

    public record HealthResponse(String status, String service) {}

    public record FileInfo(
            String id,
            @JsonAlias("original_name") String originalName,
            @JsonAlias("content_type") String contentType,
            long size,
            String description,
            @JsonAlias("stored_name") String storedName
    ) {}
}
