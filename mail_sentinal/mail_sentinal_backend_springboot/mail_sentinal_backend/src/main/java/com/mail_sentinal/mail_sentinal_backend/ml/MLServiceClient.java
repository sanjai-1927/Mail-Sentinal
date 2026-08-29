package com.mail_sentinal.mail_sentinal_backend.ml;

import com.mail_sentinal.mail_sentinal_backend.model.Email;
import com.mail_sentinal.mail_sentinal_backend.model.FraudResult;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import java.util.HashMap;
import java.util.Map;

@Service
@RequiredArgsConstructor
public class MLServiceClient {

    private final RestTemplate restTemplate = new RestTemplate();

    @Value("${ml.service.url}")
    private String mlServiceUrl;


    public FraudResult analyzeEmail(Email email) {
        Map<String, Object> request = new HashMap<>();
        request.put("sender", email.getSenderMail());
        request.put("subject", email.getMailSubject());
        request.put("body", email.getMailBody());

        // Call ML service
        ResponseEntity<Map> response = restTemplate.postForEntity(mlServiceUrl, request, Map.class);

        // Extract result
        boolean isFraud = false;
        double confidence = 0.0;

        if (response.getStatusCode().is2xxSuccessful() && response.getBody() != null) {
            Map<String, Object> body = response.getBody();
            isFraud = (Boolean) body.getOrDefault("is_fraud", false);
            confidence = ((Number) body.getOrDefault("confidence", 0)).doubleValue();
        }

        // Build FraudResult object
        FraudResult result = new FraudResult();
        result.setEmail(email);
        result.setFraud(isFraud);
        result.setConfidence(confidence);

        return result;
    }

}
