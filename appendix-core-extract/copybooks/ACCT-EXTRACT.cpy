      * Synthetic core extract record. 52 bytes, EBCDIC (code page 037).
       01  ACCT-EXTRACT-REC.
           05  ACCT-NO         PIC X(10).
           05  CUST-NAME       PIC X(20).
           05  TXN-AMT         PIC S9(7)V99 COMP-3.
           05  POST-DATE       PIC 9(8).
           05  STATUS-CD       PIC X(1).
           05  FILLER          PIC X(8).
