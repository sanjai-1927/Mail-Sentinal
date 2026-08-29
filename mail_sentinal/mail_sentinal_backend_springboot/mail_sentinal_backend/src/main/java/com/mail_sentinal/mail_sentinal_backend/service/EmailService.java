package com.mail_sentinal.mail_sentinal_backend.service;


import com.mail_sentinal.mail_sentinal_backend.ml.MLServiceClient;
import com.mail_sentinal.mail_sentinal_backend.model.Email;
import com.mail_sentinal.mail_sentinal_backend.model.FraudResult;
import com.mail_sentinal.mail_sentinal_backend.repository.EmailRepository;
import com.mail_sentinal.mail_sentinal_backend.repository.FraudResultRepository;
import com.mail_sentinal.mail_sentinal_backend.sms.SmsService;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import javax.mail.*;
import javax.mail.search.FlagTerm;
import java.util.ArrayList;
import java.util.List;
import java.util.Properties;


@Service
@RequiredArgsConstructor
public class EmailService {

    private final EmailRepository emailRepository;
    private final FraudResultRepository fraudResultRepository;
    private final MLServiceClient mlServiceClient;
    private final SmsService smsService;


    @Value("${gmail.username}")
    private String username;

    @Value("${gmail.password}")
    private String password;

    @Value("${gmail.host}")
    private String host;

    @Value("${gmail.port}")
    private String port;

    private final RestTemplate restTemplate = new RestTemplate();

    public List<Email> fetchNewEmailsFromInbox() {
        List<Email> newEmails = new ArrayList<>();

        try {
            Properties props = new Properties();
            props.put("mail.store.protocol", "imaps");
            Session session = Session.getDefaultInstance(props, null);
            Store store = session.getStore("imaps");
            store.connect(host, Integer.parseInt(port), username, password);

            Folder inbox = store.getFolder("INBOX");
            inbox.open(Folder.READ_WRITE);

            // Fetch unseen emails
            Message[] messages = inbox.search(new FlagTerm(new Flags(Flags.Flag.SEEN), false));

            for (Message message : messages) {
                String sender = message.getFrom()[0].toString();
                String subject = message.getSubject();
                String body = message.getContent().toString();

                Email email = new Email();
                email.setSenderMail(sender);
                email.setMailSubject(subject);
                email.setMailBody(body);
                emailRepository.save(email);  // save email first
                newEmails.add(email);

                message.setFlag(Flags.Flag.SEEN, true);
            }

            inbox.close(false);
            store.close();

        } catch (Exception e) {
            e.printStackTrace();
        }

        return newEmails;
    }


    public void processEmail(Email email) {
        try {
            FraudResult result = mlServiceClient.analyzeEmail(email);

            // Save fraud result to DB
            fraudResultRepository.save(result);

            if (result.isFraud()){
                String smsBody = " Suspicious Email!\n" +
                        "From: " + email.getSenderMail() + "\n" +
                        "Subject: " + email.getMailSubject() + "\n" +
                        "Confidence: " + result.getConfidence();
                smsService.sendSms("+916369126386", smsBody);
            }

        } catch (Exception e) {
            e.printStackTrace();
        }
    }




}
