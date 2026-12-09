package com.ohgiraffers.filebridge.ai;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import java.time.Duration;

@Service
public class FastApiAiClient {

    private final RestClient restClient;

    public FastApiAiClient(@Value("${ai-fastapi.url}") String baseUrl) {
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(Duration.ofSeconds(3));
        factory.setReadTimeout(Duration.ofSeconds(90));
        restClient = RestClient.builder()
                .baseUrl(baseUrl)
                .requestFactory(factory)
                .build();
    }

    public AiReply ask(AiQuestion question){
        return send("api/v1/ai/answers", question);
    }

    private AiReply send(String path, AiQuestion question){
        AiReply reply = restClient.post()
                        .uri(path)
                        .contentType(MediaType.APPLICATION_JSON)
                        .body(question)     // 보낼 java 객체(AiQuestion)를 요청 JSON으로 쓴다
                        .retrieve()
                        .body(AiReply.class); // 돌아온 응답 JSON을 Java객체(AiReply)로 읽는다

        if (reply == null || reply.answer() == null || reply.answer().isBlank() 
            || !("mock".equals(reply.mode()) || "live".equals(reply.mode()))) {
                throw new RestClientException("AI 응답 형식이 올바르지 않습니다.");
        }
        return reply;
    }

    public record AiQuestion(@NotBlank @Size(max = 1000) String question) {}
    public record AiReply(String answer, String mode) {}
}
