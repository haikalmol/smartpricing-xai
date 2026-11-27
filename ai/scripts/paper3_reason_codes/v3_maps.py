# characteristic -> reason statement. Statements in quotes are Regulation B Appendix C Form C-1 / C-3 wording;
# others are creditor-specific statements ("Other, specify"), which Appendix C permits.
DQ = 'Delinquent past or present credit obligations with others'
MAP = {
 'german': {
  'status_of_existing_checking_account': 'Other: status of checking account with us',
  'duration_in_month': 'Other: amount or term of credit requested', 'credit_amount': 'Other: amount or term of credit requested',
  'credit_history': DQ, 'purpose': 'Other: purpose of credit',
  'savings_account_and_bonds': 'Other: insufficient savings',
  'present_employment_since': 'Length of employment',
  'installment_rate_in_percentage_of_disposable_income': 'Excessive obligations in relation to income',
  'other_installment_plans': 'Excessive obligations in relation to income',
  'number_of_people_being_liable_to_provide_maintenance_for': 'Excessive obligations in relation to income',
  'other_debtors_or_guarantors': 'Other: no co-applicant or guarantor',
  'present_residence_since': 'Length of residence', 'housing': 'Other: housing status',
  'property': 'Value or type of collateral not sufficient',
  'number_of_existing_credits_at_this_bank': 'Other: number of existing credits with us',
  'job': 'Type of occupation', 'telephone': 'Other: no registered telephone'},
 'taiwan': {**{c: 'Poor credit performance with us' for c in ['PAY_0', 'PAY_2', 'PAY_3', 'PAY_4', 'PAY_5', 'PAY_6']},
            **{f'BILL_AMT{i}': 'Other: level of outstanding balances' for i in range(1, 7)},
            **{f'PAY_AMT{i}': 'Other: amount of recent payments' for i in range(1, 7)},
            'LIMIT_BAL': 'Other: current credit limit'},
 'heloc': {
  'ExternalRiskEstimate': 'Other: external risk estimate',
  'MSinceOldestTradeOpen': 'Limited credit experience', 'AverageMInFile': 'Limited credit experience',
  'MSinceMostRecentTradeOpen': 'Limited credit experience',
  'NumSatisfactoryTrades': 'Insufficient number of credit references provided', 'NumTotalTrades': 'Insufficient number of credit references provided',
  'NumTradesOpeninLast12M': 'Other: number of recently opened accounts',
  'PercentInstallTrades': 'Unacceptable type of credit references provided',
  'NumTrades60Ever2DerogPubRec': DQ, 'NumTrades90Ever2DerogPubRec': DQ, 'PercentTradesNeverDelq': DQ,
  'MSinceMostRecentDelq': DQ, 'MaxDelq2PublicRecLast12M': DQ, 'MaxDelqEver': DQ,
  'MSinceMostRecentInqexcl7days': 'Number of recent inquiries on credit bureau report',
  'NumInqLast6M': 'Number of recent inquiries on credit bureau report', 'NumInqLast6Mexcl7days': 'Number of recent inquiries on credit bureau report',
  'NetFractionRevolvingBurden': 'Other: proportion of balances to credit limits', 'NetFractionInstallBurden': 'Other: proportion of balances to credit limits',
  'NumRevolvingTradesWBalance': 'Other: number of accounts with balances', 'NumInstallTradesWBalance': 'Other: number of accounts with balances',
  'NumBank2NatlTradesWHighUtilization': 'Other: proportion of balances to credit limits', 'PercentTradesWBalance': 'Other: number of accounts with balances'},
}
