package com.mail_sentinal.mail_sentinal_backend.sms;


import com.twilio.type.PhoneNumber;
import org.springframework.stereotype.Service;
import com.twilio.Twilio;
import com.twilio.rest.api.v2010.account.Message;


@Service
public class SmsService {


    private final String ACCOUNT_SID = "ACb88cfc9cbe86e2ea8a74b742f8b8659a";
    private final String AUTH_TOKEN = "60f06694b7f3af71adef62df37f49059";
    private final String FROM_NUMBER = "+916369126386";

    public SmsService() {
        Twilio.init(ACCOUNT_SID, AUTH_TOKEN);
    }

    public void sendSms(String to,String messageBody){
        Message.creator(
                new PhoneNumber(to),
                new PhoneNumber(FROM_NUMBER),
                messageBody
        ).create();
    }




}

