package com.mail_sentinal.mail_sentinal_backend.controller;

import com.mail_sentinal.mail_sentinal_backend.model.FraudResult;
import com.mail_sentinal.mail_sentinal_backend.service.AnalyticsService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/analytics")
@RequiredArgsConstructor
public class AnalyticsController {


    private final AnalyticsService analyticsService;


    @GetMapping("/viewall")
    public ResponseEntity<List<FraudResult>> viewAllAnalytics(){
        List<FraudResult> fraudResult=analyticsService.viewAllAnalytics();
        return ResponseEntity.ok(fraudResult);
    }
}
