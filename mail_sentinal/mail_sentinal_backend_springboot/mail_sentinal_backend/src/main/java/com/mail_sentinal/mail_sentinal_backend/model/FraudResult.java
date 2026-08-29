package com.mail_sentinal.mail_sentinal_backend.model;

import jakarta.persistence.*;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import org.springframework.data.annotation.CreatedDate;
import org.springframework.data.jpa.domain.support.AuditingEntityListener;

import java.time.LocalDateTime;

@Entity
@AllArgsConstructor
@NoArgsConstructor
@Getter
@Setter
@EntityListeners(AuditingEntityListener.class)
public class FraudResult {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private long fraudResultId;

    @OneToOne
    private Email email;

    private boolean isFraud;

    private double confidence;


    @CreatedDate
    @Column(updatable = false)
    private LocalDateTime analyzedAt;

}
