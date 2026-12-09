package com.ohgiraffers.filebridge.ai;

import com.ohgiraffers.filebridge.ai.FastApiAiClient.AiQuestion;
import com.ohgiraffers.filebridge.ai.FastApiAiClient.AiReply;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Pattern;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.method.annotation.HandlerMethodValidationException;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestClientResponseException;

import java.util.Map;

@RestController
@RequestMapping("/api/ai")
public class AiController {

    private final FastApiAiClient aiClient;

    public AiController(FastApiAiClient aiClient) {
        this.aiClient = aiClient;
    }

    @PostMapping("/answers")
    public AiReply ask(@Valid @RequestBody AiQuestion question) {
        return aiClient.ask(question);
    }

    @ExceptionHandler(HandlerMethodValidationException.class)
    public ResponseEntity<?> invalidConversationRequest() {
        return ResponseEntity.badRequest().body(Map.of(
                "code", "INVALID_REQUEST", "message", "질문과 대화 ID 형식을 확인하세요."));
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<?> invalidQuestion() {
        return ResponseEntity.badRequest().body(Map.of(
                "code", "INVALID_QUESTION", "message", "질문을 1~1000자로 입력하세요."));
    }

    @ExceptionHandler(RestClientResponseException.class)
    public ResponseEntity<?> upstreamRejected(RestClientResponseException error) {
        HttpStatus status = error.getStatusCode().is5xxServerError()
                ? HttpStatus.SERVICE_UNAVAILABLE : HttpStatus.BAD_GATEWAY;
        return ResponseEntity.status(status).body(Map.of(
                "code", "AI_SERVICE_REJECTED",
                "message", "AI 서비스가 요청을 처리하지 못했습니다. 잠시 후 다시 시도하세요."));
    }

    @ExceptionHandler(RestClientException.class)
    public ResponseEntity<?> aiUnavailable() {
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).body(Map.of(
                "code", "AI_SERVICE_UNAVAILABLE",
                "message", "AI 서비스의 정상 응답을 받지 못했습니다."));
    }
}
