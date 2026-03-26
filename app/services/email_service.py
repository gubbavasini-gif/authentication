import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import logging
from typing import Optional, Dict, Any
from datetime import datetime
from pathlib import Path
import jinja2
from app.core.config import settings

logger = logging.getLogger(__name__)

class EmailService:
    """Professional Email Service for Real Estate Platform"""
    
    # Email templates directory
    TEMPLATES_DIR = Path(__file__).parent.parent / "templates" / "emails"
    
    def __init__(self):
        """Initialize with your .env variables"""
        # Get variables from your .env file
        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.smtp_user = settings.SMTP_USER
        self.smtp_password = settings.SMTP_PASSWORD
        self.sender_email = settings.EMAIL_FROM
        self.email_service = settings.EMAIL_SERVICE
        self.otp_expire_minutes = settings.OTP_EXPIRE_MINUTES
        
        # Default values
        self.frontend_url = "http://localhost:3000"
        self.support_email = "support@realestate.com"
        self.company_name = "Real Estate Platform"
        
        # Initialize template engine
        self.template_env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(self.TEMPLATES_DIR),
            autoescape=True
        )
        
        logger.info(f"Email Service initialized with {self.email_service}")
    
    # ========== EMAIL SENDING CORE ==========
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send email with HTML content"""
        
        # Mock mode if EMAIL_SERVICE is not 'smtp'
        if self.email_service.lower() != "smtp":
            logger.info(f"[MOCK] Email to: {to_email}, Subject: {subject}")
            print(f"\n{'-'*60}")
            print(f"📧 EMAIL (Development Mode)")
            print(f"To: {to_email}")
            print(f"Subject: {subject}")
            print(f"{'-'*60}\n")
            return {"success": True, "message": "Email sent (mock mode)"}
        
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = f'{self.company_name} <{self.sender_email}>'
            msg['To'] = to_email
            
            # Add text version if provided
            if text_content:
                msg.attach(MIMEText(text_content, 'plain'))
            
            # Add HTML version
            msg.attach(MIMEText(html_content, 'html'))
            
            # Send email via SMTP
            return await self._send_smtp_email(msg, to_email)
            
        except Exception as e:
            logger.error(f"Email sending failed: {str(e)}", exc_info=True)
            return {"success": False, "error": str(e)}
    
    async def _send_smtp_email(self, msg: MIMEMultipart, to_email: str) -> Dict[str, Any]:
        """Send email via SMTP using .env credentials"""
        try:
            # Create SMTP connection
            server = smtplib.SMTP(self.smtp_host, self.smtp_port)
            server.starttls()
            
            # Login with credentials from .env
            server.login(self.smtp_user, self.smtp_password)
            
            # Send email
            server.send_message(msg)
            server.quit()
            
            logger.info(f"Email sent successfully to {to_email}")
            return {"success": True, "message": "Email sent successfully"}
            
        except smtplib.SMTPAuthenticationError:
            error_msg = "SMTP Authentication failed. Check your credentials."
            logger.error(error_msg)
            return {"success": False, "error": error_msg}
        except Exception as e:
            logger.error(f"SMTP error: {str(e)}")
            return {"success": False, "error": str(e)}
    
    # ========== PROFESSIONAL EMAIL TEMPLATES ==========
    
    def _get_professional_template(self, title: str, content: str, user_name: str = "User") -> str:
        """Get professional HTML email template"""
        current_year = datetime.now().year
        
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{title}</title>
            <style>
                body {{
                    font-family: 'Helvetica Neue', Arial, sans-serif;
                    line-height: 1.6;
                    color: #2c3e50;
                    margin: 0;
                    padding: 0;
                    background-color: #f8f9fa;
                }}
                .container {{
                    max-width: 600px;
                    margin: 20px auto;
                    background-color: #ffffff;
                    border-radius: 8px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                    overflow: hidden;
                }}
                .header {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    padding: 30px 20px;
                    text-align: center;
                }}
                .header h1 {{
                    margin: 0;
                    color: #ffffff;
                    font-size: 24px;
                    font-weight: 500;
                }}
                .content {{
                    padding: 40px 30px;
                    background-color: #ffffff;
                }}
                .content h2 {{
                    color: #2c3e50;
                    font-size: 20px;
                    margin-top: 0;
                    margin-bottom: 20px;
                    font-weight: 500;
                }}
                .otp-container {{
                    background-color: #f8f9fa;
                    border: 1px solid #e9ecef;
                    border-radius: 6px;
                    padding: 30px;
                    text-align: center;
                    margin: 25px 0;
                }}
                .otp-code {{
                    font-family: 'Courier New', monospace;
                    font-size: 36px;
                    font-weight: 600;
                    color: #667eea;
                    letter-spacing: 5px;
                }}
                .info-box {{
                    background-color: #f0f7ff;
                    border-left: 4px solid #667eea;
                    padding: 15px 20px;
                    margin: 20px 0;
                    border-radius: 4px;
                }}
                .info-box p {{
                    margin: 5px 0;
                    color: #2c3e50;
                }}
                .button {{
                    display: inline-block;
                    padding: 12px 30px;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: #ffffff;
                    text-decoration: none;
                    border-radius: 6px;
                    font-weight: 500;
                    margin: 20px 0;
                }}
                .footer {{
                    padding: 20px 30px;
                    background-color: #f8f9fa;
                    border-top: 1px solid #e9ecef;
                    text-align: center;
                    color: #6c757d;
                    font-size: 14px;
                }}
                .footer p {{
                    margin: 5px 0;
                }}
                .divider {{
                    height: 1px;
                    background-color: #e9ecef;
                    margin: 25px 0;
                }}
                .status-badge {{
                    display: inline-block;
                    padding: 6px 12px;
                    border-radius: 4px;
                    font-size: 14px;
                    font-weight: 500;
                }}
                .status-success {{
                    background-color: #d4edda;
                    color: #155724;
                }}
                .status-pending {{
                    background-color: #fff3cd;
                    color: #856404;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>{self.company_name}</h1>
                </div>
                
                <div class="content">
                    <h2>{title}</h2>
                    <p>Dear {user_name},</p>
                    
                    {content}
                    
                    <div class="divider"></div>
                    
                    <p style="color: #6c757d; font-size: 14px;">
                        This is an automated message. Please do not reply to this email.
                    </p>
                </div>
                
                <div class="footer">
                    <p>&copy; {current_year} {self.company_name}. All rights reserved.</p>
                    <p>
                        <a href="{self.frontend_url}/privacy" style="color: #667eea; text-decoration: none;">Privacy Policy</a>
                        &nbsp;|&nbsp;
                        <a href="{self.frontend_url}/terms" style="color: #667eea; text-decoration: none;">Terms of Service</a>
                    </p>
                    <p>Need help? Contact us at <a href="mailto:{self.support_email}" style="color: #667eea; text-decoration: none;">{self.support_email}</a></p>
                </div>
            </div>
        </body>
        </html>
        """
    
    # ========== OTP VERIFICATION EMAILS ==========
    
    async def send_otp_email(
        self,
        to_email: str,
        otp_code: str,
        user_name: Optional[str] = "User"
    ) -> Dict[str, Any]:
        """Send OTP verification email"""
        subject = "Your OTP Verification Code"
        
        content = f"""
        <p>Thank you for choosing {self.company_name}. To complete your verification, please use the following OTP code:</p>
        
        <div class="otp-container">
            <div class="otp-code">{otp_code}</div>
            <p style="color: #6c757d; margin: 10px 0 0 0;">This code will expire in {self.otp_expire_minutes} minutes</p>
        </div>
        
        <div class="info-box">
            <p><strong>Security Tips:</strong></p>
            <p>• Never share this OTP with anyone</p>
            <p>• Our team will never ask for your OTP</p>
            <p>• If you didn't request this, please ignore this email</p>
        </div>
        
        <p>If you need assistance, please contact our support team.</p>
        """
        
        html_content = self._get_professional_template("Verification Code", content, user_name)
        
        text_content = f"""
        Dear {user_name},
        
        Your OTP verification code is: {otp_code}
        
        This code will expire in {self.otp_expire_minutes} minutes.
        
        Security Tips:
        - Never share this OTP with anyone
        - Our team will never ask for your OTP
        - If you didn't request this, please ignore this email
        
        Need help? Contact us at {self.support_email}
        
        Best regards,
        {self.company_name} Team
        """
        
        return await self.send_email(to_email, subject, html_content, text_content)
    
    async def send_password_reset_email(
        self,
        to_email: str,
        otp_code: str,
        user_name: Optional[str] = "User"
    ) -> Dict[str, Any]:
        """Send password reset OTP email"""
        subject = "Password Reset Request"
        
        content = f"""
        <p>We received a request to reset your password for your {self.company_name} account.</p>
        
        <div class="otp-container">
            <div class="otp-code">{otp_code}</div>
            <p style="color: #6c757d; margin: 10px 0 0 0;">This code will expire in {self.otp_expire_minutes} minutes</p>
        </div>
        
        <div class="info-box">
            <p><strong>Next Steps:</strong></p>
            <p>1. Enter this code on the password reset page</p>
            <p>2. Create a new strong password</p>
            <p>3. Log in with your new password</p>
        </div>
        
        <p>If you didn't request a password reset, please ignore this email or contact support if you have concerns.</p>
        """
        
        html_content = self._get_professional_template("Password Reset", content, user_name)
        
        text_content = f"""
        Dear {user_name},
        
        We received a request to reset your password.
        
        Your password reset code is: {otp_code}
        
        This code will expire in {self.otp_expire_minutes} minutes.
        
        If you didn't request a password reset, please ignore this email.
        
        Need help? Contact us at {self.support_email}
        
        Best regards,
        {self.company_name} Team
        """
        
        return await self.send_email(to_email, subject, html_content, text_content)
    
    # ========== KYC EMAILS ==========
    
    async def send_kyc_submitted_email(
        self,
        to_email: str,
        user_name: str,
        kyc_id: str,
        user_type: str
    ) -> Dict[str, Any]:
        """Send KYC submitted confirmation"""
        subject = "KYC Verification Submitted"
        
        content = f"""
        <p>Your KYC verification has been successfully submitted and is now under review.</p>
        
        <div class="info-box">
            <p><strong>Submission Details:</strong></p>
            <p>Reference ID: {kyc_id}</p>
            <p>Account Type: {user_type}</p>
            <p>Status: <span class="status-badge status-pending">Under Review</span></p>
        </div>
        
        <p><strong>What happens next?</strong></p>
        <p>Our verification team will review your documents within 24-48 hours. You will receive another email once the verification is complete.</p>
        
        <p>While we review your documents, you can continue to browse properties and save your searches.</p>
        """
        
        html_content = self._get_professional_template("KYC Submission Confirmation", content, user_name)
        
        text_content = f"""
        Dear {user_name},
        
        Your KYC verification has been submitted successfully.
        
        Reference ID: {kyc_id}
        Account Type: {user_type}
        Status: Under Review
        
        Our team will review your documents within 24-48 hours.
        You will be notified once the verification is complete.
        
        Best regards,
        Verification Team
        {self.company_name}
        """
        
        return await self.send_email(to_email, subject, html_content, text_content)
    
    async def send_kyc_approved_email(
        self,
        to_email: str,
        user_name: str,
        kyc_level: str
    ) -> Dict[str, Any]:
        """Send KYC approval notification"""
        subject = "KYC Verification Approved"
        
        content = f"""
        <p>Congratulations! Your KYC verification has been approved.</p>
        
        <div class="info-box">
            <p><strong>Verification Details:</strong></p>
            <p>Verification Level: {kyc_level}</p>
            <p>Status: <span class="status-badge status-success">Approved</span></p>
        </div>
        
        <p><strong>What's next?</strong></p>
        <p>With your KYC verified, you now have full access to all platform features including:</p>
        <ul style="color: #2c3e50;">
            <li>Listing properties for sale/rent</li>
            <li>Contacting sellers and agents</li>
            <li>Accessing premium property details</li>
        </ul>
        
        <p style="text-align: center;">
            <a href="{self.frontend_url}/dashboard" class="button">Go to Dashboard</a>
        </p>
        """
        
        html_content = self._get_professional_template("KYC Verification Approved", content, user_name)
        
        text_content = f"""
        Dear {user_name},
        
        Congratulations! Your KYC verification has been approved.
        
        Verification Level: {kyc_level}
        
        You now have full access to all platform features including:
        - Listing properties
        - Contacting sellers and agents
        - Premium property details
        
        Visit your dashboard to get started: {self.frontend_url}/dashboard
        
        Best regards,
        Verification Team
        {self.company_name}
        """
        
        return await self.send_email(to_email, subject, html_content, text_content)
    
    async def send_kyc_rejected_email(
        self,
        to_email: str,
        user_name: str,
        reason: str
    ) -> Dict[str, Any]:
        """Send KYC rejection notification"""
        subject = "KYC Verification Update"
        
        content = f"""
        <p>Thank you for submitting your KYC documents for verification.</p>
        
        <div class="info-box">
            <p><strong>Status Update:</strong></p>
            <p>Status: <span class="status-badge status-pending">Needs Review</span></p>
        </div>
        
        <p>Unfortunately, we were unable to verify your documents at this time.</p>
        
        <p><strong>Reason:</strong></p>
        <div style="background-color: #f8f9fa; padding: 15px; border-radius: 4px; margin: 15px 0;">
            <p style="margin: 0;">{reason}</p>
        </div>
        
        <p><strong>Next Steps:</strong></p>
        <ol style="color: #2c3e50;">
            <li>Review the reason provided above</li>
            <li>Ensure your documents are clear and legible</li>
            <li>Upload corrected documents</li>
            <li>Submit your KYC for review again</li>
        </ol>
        
        <p>If you need assistance, please contact our support team.</p>
        """
        
        html_content = self._get_professional_template("KYC Verification Update", content, user_name)
        
        text_content = f"""
        Dear {user_name},
        
        We were unable to verify your KYC documents at this time.
        
        Reason: {reason}
        
        Next Steps:
        1. Review the reason provided
        2. Ensure your documents are clear and legible
        3. Upload corrected documents
        4. Submit your KYC for review again
        
        Need assistance? Contact us at {self.support_email}
        
        Best regards,
        Verification Team
        {self.company_name}
        """
        
        return await self.send_email(to_email, subject, html_content, text_content)
    
    # ========== ACCOUNT EMAILS ==========
    
    async def send_account_suspended_email(
        self,
        to_email: str,
        user_name: str,
        reason: str,
        duration: str,
        suspended_until: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Send account suspension notification"""
        subject = "Account Suspension Notice"
        
        duration_text = f"for {duration}" if duration != "Permanent" else "permanently"
        until_text = f" until {suspended_until.strftime('%B %d, %Y')}" if suspended_until else ""
        
        content = f"""
        <p>We need to inform you that your {self.company_name} account has been suspended {duration_text}{until_text}.</p>
        
        <div class="info-box">
            <p><strong>Suspension Details:</strong></p>
            <p>Reason: {reason}</p>
            <p>Duration: {duration}</p>
            {f'<p>Valid Until: {suspended_until.strftime("%B %d, %Y")}</p>' if suspended_until else ''}
        </div>
        
        <p><strong>What this means:</strong></p>
        <ul style="color: #2c3e50;">
            <li>You cannot log into your account during this period</li>
            <li>Your listings may be temporarily hidden</li>
            <li>You won't receive notifications</li>
        </ul>
        
        <p>If you believe this suspension is in error, please contact our support team immediately.</p>
        """
        
        html_content = self._get_professional_template("Account Suspension Notice", content, user_name)
        
        text_content = f"""
        Dear {user_name},
        
        Your {self.company_name} account has been suspended {duration_text}{until_text}.
        
        Reason: {reason}
        Duration: {duration}
        {f'Valid Until: {suspended_until.strftime("%Y-%m-%d")}' if suspended_until else ''}
        
        During this period:
        - You cannot log into your account
        - Your listings may be hidden
        - You won't receive notifications
        
        If you believe this is an error, please contact support immediately.
        
        Best regards,
        {self.company_name} Team
        """
        
        return await self.send_email(to_email, subject, html_content, text_content)
    
    async def send_account_unsuspended_email(
        self,
        to_email: str,
        user_name: str,
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send account unsuspension notification"""
        subject = "Account Reactivated"
        
        notes_section = f"""
        <div class="info-box">
            <p><strong>Note:</strong> {notes}</p>
        </div>
        """ if notes else ""
        
        content = f"""
        <p>Good news! Your {self.company_name} account has been reactivated.</p>
        
        {notes_section}
        
        <p><strong>You can now:</strong></p>
        <ul style="color: #2c3e50;">
            <li>Log in to your account normally</li>
            <li>Access all platform features</li>
            <li>Manage your listings</li>
        </ul>
        
        <p style="text-align: center;">
            <a href="{self.frontend_url}/login" class="button">Log In Now</a>
        </p>
        
        <p>If you have any questions, please don't hesitate to contact our support team.</p>
        """
        
        html_content = self._get_professional_template("Account Reactivated", content, user_name)
        
        text_content = f"""
        Dear {user_name},
        
        Your {self.company_name} account has been reactivated.
        
        {f'Note: {notes}' if notes else ''}
        
        You can now:
        - Log in to your account
        - Access all platform features
        - Manage your listings
        
        Log in here: {self.frontend_url}/login
        
        Best regards,
        {self.company_name} Team
        """
        
        return await self.send_email(to_email, subject, html_content, text_content)
    
    async def send_document_uploaded_email(
        self,
        to_email: str,
        user_name: str,
        document_name: str,
        next_document: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send document uploaded confirmation"""
        subject = "Document Uploaded Successfully"
        
        next_step = f"""
        <p><strong>Next Step:</strong> Please upload your {next_document} to complete the verification process.</p>
        """ if next_document else ""
        
        content = f"""
        <p>Your document has been uploaded successfully.</p>
        
        <div class="info-box">
            <p><strong>Document Details:</strong></p>
            <p>Document: {document_name}</p>
            <p>Status: <span class="status-badge status-pending">Pending Review</span></p>
        </div>
        
        {next_step}
        
        <p>Our verification team will review your document shortly. You will receive a notification once the verification is complete.</p>
        
        <p>Typically, document verification takes 2-24 hours.</p>
        """
        
        html_content = self._get_professional_template("Document Upload Confirmation", content, user_name)
        
        text_content = f"""
        Dear {user_name},
        
        Your {document_name} has been uploaded successfully.
        
        Status: Pending Review
        {f'Next Step: Upload your {next_document}' if next_document else ''}
        
        Our team will review your document within 2-24 hours.
        
        Best regards,
        {self.company_name} Team
        """
        
        return await self.send_email(to_email, subject, html_content, text_content)
    async def send_property_approved_email(
        self,
        to_email: str,
        user_name: str,
        property_id: str,
        property_location: str
    ) -> Dict[str, Any]:
        """Send property approval email to seller"""
        subject = "✅ Your Property Listing is Approved!"
        
        content = f"""
        <p>Congratulations! Your property listing has been approved.</p>
        
        <div style="background: #d4edda; padding: 20px; border-radius: 8px; margin: 20px 0;">
            <p><strong>Property ID:</strong> {property_id}</p>
            <p><strong>Location:</strong> {property_location}</p>
            <p><strong>Status:</strong> <span style="color: #155724;">Approved & Live</span></p>
        </div>
        
        <p>Your property is now visible to potential buyers on our platform.</p>
        
        <p>You can view your listing in your dashboard.</p>
        """
        
        html_content = self._get_professional_template("Property Listing Approved", content, user_name)
        
        text_content = f"""
        Dear {user_name},
        
        Your property listing has been approved!
        
        Property ID: {property_id}
        Location: {property_location}
        Status: Approved & Live
        
        Your property is now visible to potential buyers.
        
        Best regards,
        {self.company_name} Team
        """
        
        return await self.send_email(to_email, subject, html_content, text_content)


    async def send_property_rejected_email(
        self,
        to_email: str,
        user_name: str,
        property_id: str,
        property_location: str,
        reason: str
    ) -> Dict[str, Any]:
        """Send property rejection email to seller"""
        subject = "📝 Update on Your Property Listing"
        
        content = f"""
        <p>Thank you for listing your property with us.</p>
        
        <div style="background: #f8d7da; padding: 20px; border-radius: 8px; margin: 20px 0;">
            <p><strong>Property ID:</strong> {property_id}</p>
            <p><strong>Location:</strong> {property_location}</p>
            <p><strong>Status:</strong> <span style="color: #721c24;">Not Approved</span></p>
        </div>
        
        <p><strong>Reason:</strong></p>
        <div style="background: #f8f9fa; padding: 15px; border-radius: 4px; margin: 15px 0;">
            <p>{reason}</p>
        </div>
        
        <p>Please address the issues mentioned above and resubmit your listing.</p>
        
        <p>If you need assistance, please contact our support team.</p>
        """
        
        html_content = self._get_professional_template("Property Listing Update", content, user_name)
        
        text_content = f"""
        Dear {user_name},
        
        Your property listing needs attention.
        
        Property ID: {property_id}
        Location: {property_location}
        Status: Not Approved
        
        Reason: {reason}
        
        Please address these issues and resubmit your listing.
        
        Best regards,
        {self.company_name} Team
        """
        
        return await self.send_email(to_email, subject, html_content, text_content)

# Create singleton instance
email_service = EmailService()