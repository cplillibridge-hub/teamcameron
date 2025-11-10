import { useState } from 'react';
import './LandingPage.css';

function LandingPage() {
  const [loanAmount, setLoanAmount] = useState(300000);
  const [interestRate, setInterestRate] = useState(6.5);
  const [loanTerm, setLoanTerm] = useState(30);
  const [contactForm, setContactForm] = useState({
    name: '',
    email: '',
    phone: '',
    message: ''
  });

  // Calculate monthly payment
  const calculateMonthlyPayment = () => {
    const principal = loanAmount;
    const monthlyRate = interestRate / 100 / 12;
    const numberOfPayments = loanTerm * 12;

    const monthlyPayment = principal *
      (monthlyRate * Math.pow(1 + monthlyRate, numberOfPayments)) /
      (Math.pow(1 + monthlyRate, numberOfPayments) - 1);

    return monthlyPayment.toFixed(2);
  };

  const handleContactSubmit = (e) => {
    e.preventDefault();
    // In a real app, this would send to backend
    alert('Thank you for your interest! We\'ll contact you soon.');
    setContactForm({ name: '', email: '', phone: '', message: '' });
  };

  return (
    <div className="landing-page">
      {/* Hero Section */}
      <section className="hero">
        <div className="hero-content">
          <h1>Your Dream Home Awaits</h1>
          <p className="hero-subtitle">
            Expert mortgage guidance with competitive rates and personalized service.
            Let's make homeownership a reality.
          </p>
          <div className="hero-actions">
            <a href="#calculator" className="btn btn-hero-primary">Calculate Payment</a>
            <a href="#contact" className="btn btn-hero-secondary">Get Pre-Qualified</a>
          </div>
          <div className="hero-stats">
            <div className="hero-stat">
              <span className="stat-number">$2B+</span>
              <span className="stat-label">Loans Funded</span>
            </div>
            <div className="hero-stat">
              <span className="stat-number">5,000+</span>
              <span className="stat-label">Happy Homeowners</span>
            </div>
            <div className="hero-stat">
              <span className="stat-number">4.9★</span>
              <span className="stat-label">Client Rating</span>
            </div>
          </div>
        </div>
      </section>

      {/* Current Rates Section */}
      <section className="rates-section">
        <div className="section-content">
          <h2>Today's Mortgage Rates</h2>
          <p className="section-subtitle">Competitive rates updated daily</p>
          <div className="rates-grid">
            <div className="rate-card">
              <h3>30-Year Fixed</h3>
              <div className="rate-value">6.50%</div>
              <p className="rate-apr">6.62% APR</p>
            </div>
            <div className="rate-card">
              <h3>15-Year Fixed</h3>
              <div className="rate-value">5.75%</div>
              <p className="rate-apr">5.89% APR</p>
            </div>
            <div className="rate-card">
              <h3>5/1 ARM</h3>
              <div className="rate-value">6.00%</div>
              <p className="rate-apr">6.85% APR</p>
            </div>
            <div className="rate-card">
              <h3>FHA 30-Year</h3>
              <div className="rate-value">6.25%</div>
              <p className="rate-apr">6.45% APR</p>
            </div>
          </div>
          <p className="rates-disclaimer">
            *Rates shown are for example purposes only and may vary based on credit score,
            down payment, and other factors.
          </p>
        </div>
      </section>

      {/* Loan Types Section */}
      <section className="loan-types-section">
        <div className="section-content">
          <h2>Loan Programs We Offer</h2>
          <p className="section-subtitle">Find the perfect loan for your situation</p>
          <div className="loan-types-grid">
            <div className="loan-type-card">
              <div className="loan-icon">🏡</div>
              <h3>Conventional</h3>
              <p>
                Traditional financing with competitive rates. Ideal for borrowers with
                good credit and stable income. Down payments as low as 3%.
              </p>
              <ul className="loan-features">
                <li>Down payment from 3%</li>
                <li>Fixed or adjustable rates</li>
                <li>Loan limits up to $766,550</li>
              </ul>
            </div>
            <div className="loan-type-card">
              <div className="loan-icon">🇺🇸</div>
              <h3>FHA Loans</h3>
              <p>
                Government-backed loans perfect for first-time buyers. Lower credit
                requirements and down payments as low as 3.5%.
              </p>
              <ul className="loan-features">
                <li>Down payment from 3.5%</li>
                <li>Credit scores from 580</li>
                <li>Easier qualification</li>
              </ul>
            </div>
            <div className="loan-type-card">
              <div className="loan-icon">⭐</div>
              <h3>VA Loans</h3>
              <p>
                Exclusive benefit for military service members and veterans.
                $0 down payment and no PMI required.
              </p>
              <ul className="loan-features">
                <li>$0 down payment</li>
                <li>No PMI required</li>
                <li>Competitive rates</li>
              </ul>
            </div>
            <div className="loan-type-card">
              <div className="loan-icon">🌾</div>
              <h3>USDA Loans</h3>
              <p>
                Rural property financing with $0 down for eligible areas.
                Great for suburban and rural homebuyers.
              </p>
              <ul className="loan-features">
                <li>$0 down payment</li>
                <li>Low mortgage insurance</li>
                <li>Income limits apply</li>
              </ul>
            </div>
            <div className="loan-type-card">
              <div className="loan-icon">💎</div>
              <h3>Jumbo Loans</h3>
              <p>
                Financing for luxury properties above conventional loan limits.
                Competitive rates for high-value homes.
              </p>
              <ul className="loan-features">
                <li>Loans above $766,550</li>
                <li>Luxury property financing</li>
                <li>Flexible terms</li>
              </ul>
            </div>
            <div className="loan-type-card">
              <div className="loan-icon">🔄</div>
              <h3>Refinance</h3>
              <p>
                Lower your rate, reduce your term, or tap into your home equity.
                Let's explore your refinancing options.
              </p>
              <ul className="loan-features">
                <li>Rate & term refinance</li>
                <li>Cash-out refinance</li>
                <li>Streamline options</li>
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* Mortgage Calculator Section */}
      <section id="calculator" className="calculator-section">
        <div className="section-content">
          <h2>Mortgage Payment Calculator</h2>
          <p className="section-subtitle">Estimate your monthly payment</p>
          <div className="calculator-container">
            <div className="calculator-inputs">
              <div className="calculator-input-group">
                <label>
                  Loan Amount
                  <span className="input-value">${loanAmount.toLocaleString()}</span>
                </label>
                <input
                  type="range"
                  min="50000"
                  max="1000000"
                  step="10000"
                  value={loanAmount}
                  onChange={(e) => setLoanAmount(Number(e.target.value))}
                  className="slider"
                />
              </div>
              <div className="calculator-input-group">
                <label>
                  Interest Rate
                  <span className="input-value">{interestRate}%</span>
                </label>
                <input
                  type="range"
                  min="3"
                  max="10"
                  step="0.125"
                  value={interestRate}
                  onChange={(e) => setInterestRate(Number(e.target.value))}
                  className="slider"
                />
              </div>
              <div className="calculator-input-group">
                <label>
                  Loan Term
                  <span className="input-value">{loanTerm} years</span>
                </label>
                <input
                  type="range"
                  min="10"
                  max="30"
                  step="5"
                  value={loanTerm}
                  onChange={(e) => setLoanTerm(Number(e.target.value))}
                  className="slider"
                />
              </div>
            </div>
            <div className="calculator-result">
              <div className="result-label">Estimated Monthly Payment</div>
              <div className="result-value">${calculateMonthlyPayment().toLocaleString()}</div>
              <p className="result-disclaimer">
                *This is an estimate. Your actual payment may vary based on taxes,
                insurance, and other factors.
              </p>
              <a href="#contact" className="btn btn-primary">Get Exact Quote</a>
            </div>
          </div>
        </div>
      </section>

      {/* Why Choose Us Section */}
      <section className="benefits-section">
        <div className="section-content">
          <h2>Why Choose Us</h2>
          <p className="section-subtitle">Your success is our priority</p>
          <div className="benefits-grid">
            <div className="benefit-card">
              <div className="benefit-icon">⚡</div>
              <h3>Fast Approval</h3>
              <p>Pre-qualification in minutes, full approval in days. We move at your pace.</p>
            </div>
            <div className="benefit-card">
              <div className="benefit-icon">💰</div>
              <h3>Competitive Rates</h3>
              <p>Access to multiple lenders ensures you get the best rate available.</p>
            </div>
            <div className="benefit-card">
              <div className="benefit-icon">🤝</div>
              <h3>Expert Guidance</h3>
              <p>15+ years of experience helping clients navigate the mortgage process.</p>
            </div>
            <div className="benefit-card">
              <div className="benefit-icon">📱</div>
              <h3>24/7 Support</h3>
              <p>Questions don't wait for business hours. Neither do we.</p>
            </div>
            <div className="benefit-card">
              <div className="benefit-icon">✅</div>
              <h3>Seamless Process</h3>
              <p>Digital application, e-signatures, and real-time status updates.</p>
            </div>
            <div className="benefit-card">
              <div className="benefit-icon">🎯</div>
              <h3>Personalized Service</h3>
              <p>Every client is unique. We tailor solutions to your specific needs.</p>
            </div>
          </div>
        </div>
      </section>

      {/* Process Steps Section */}
      <section className="process-section">
        <div className="section-content">
          <h2>Your Path to Homeownership</h2>
          <p className="section-subtitle">Simple steps to your new home</p>
          <div className="process-steps">
            <div className="process-step">
              <div className="step-number">1</div>
              <h3>Get Pre-Qualified</h3>
              <p>Quick online application gives you buying power and budget clarity.</p>
            </div>
            <div className="process-step">
              <div className="step-number">2</div>
              <h3>Find Your Home</h3>
              <p>Shop with confidence knowing exactly what you can afford.</p>
            </div>
            <div className="process-step">
              <div className="step-number">3</div>
              <h3>Submit Application</h3>
              <p>Complete your full mortgage application with our easy digital process.</p>
            </div>
            <div className="process-step">
              <div className="step-number">4</div>
              <h3>Processing & Approval</h3>
              <p>We handle the paperwork while keeping you informed every step.</p>
            </div>
            <div className="process-step">
              <div className="step-number">5</div>
              <h3>Close & Move In</h3>
              <p>Sign the papers and get the keys to your new home!</p>
            </div>
          </div>
        </div>
      </section>

      {/* Testimonials Section */}
      <section className="testimonials-section">
        <div className="section-content">
          <h2>What Our Clients Say</h2>
          <p className="section-subtitle">Real stories from real homeowners</p>
          <div className="testimonials-grid">
            <div className="testimonial-card">
              <div className="stars">★★★★★</div>
              <p className="testimonial-text">
                "As a first-time homebuyer, I was nervous about the process. My loan officer
                made everything easy to understand and was always available to answer questions.
                I got a great rate and closed in just 3 weeks!"
              </p>
              <div className="testimonial-author">
                <strong>Sarah M.</strong>
                <span>First-Time Buyer</span>
              </div>
            </div>
            <div className="testimonial-card">
              <div className="stars">★★★★★</div>
              <p className="testimonial-text">
                "We refinanced our home to take advantage of lower rates. The process was
                seamless, completely digital, and we saved over $400 per month. Highly recommend!"
              </p>
              <div className="testimonial-author">
                <strong>Michael & Jennifer T.</strong>
                <span>Refinance Clients</span>
              </div>
            </div>
            <div className="testimonial-card">
              <div className="stars">★★★★★</div>
              <p className="testimonial-text">
                "As a veteran, I wanted to use my VA benefits but didn't know where to start.
                The team walked me through everything and I bought my home with $0 down.
                Couldn't be happier!"
              </p>
              <div className="testimonial-author">
                <strong>James R.</strong>
                <span>VA Loan Client</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Contact Section */}
      <section id="contact" className="contact-section">
        <div className="section-content">
          <h2>Ready to Get Started?</h2>
          <p className="section-subtitle">Let's discuss your homeownership goals</p>
          <div className="contact-container">
            <div className="contact-info">
              <h3>Get In Touch</h3>
              <div className="contact-methods">
                <div className="contact-method">
                  <div className="contact-icon">📞</div>
                  <div>
                    <strong>Phone</strong>
                    <p>(555) 123-4567</p>
                  </div>
                </div>
                <div className="contact-method">
                  <div className="contact-icon">📧</div>
                  <div>
                    <strong>Email</strong>
                    <p>loanofficer@mortgage.com</p>
                  </div>
                </div>
                <div className="contact-method">
                  <div className="contact-icon">📍</div>
                  <div>
                    <strong>Office</strong>
                    <p>123 Main Street<br />Suite 100<br />Your City, ST 12345</p>
                  </div>
                </div>
                <div className="contact-method">
                  <div className="contact-icon">🕐</div>
                  <div>
                    <strong>Hours</strong>
                    <p>Mon-Fri: 8am - 7pm<br />Sat: 9am - 5pm<br />Sun: By appointment</p>
                  </div>
                </div>
              </div>
              <div className="nmls-info">
                <p><strong>NMLS #123456</strong></p>
                <p>Licensed Mortgage Loan Officer</p>
                <p>Equal Housing Lender</p>
              </div>
            </div>
            <form className="contact-form" onSubmit={handleContactSubmit}>
              <h3>Send a Message</h3>
              <div className="form-group">
                <label htmlFor="name">Full Name *</label>
                <input
                  type="text"
                  id="name"
                  required
                  value={contactForm.name}
                  onChange={(e) => setContactForm({...contactForm, name: e.target.value})}
                />
              </div>
              <div className="form-group">
                <label htmlFor="email">Email *</label>
                <input
                  type="email"
                  id="email"
                  required
                  value={contactForm.email}
                  onChange={(e) => setContactForm({...contactForm, email: e.target.value})}
                />
              </div>
              <div className="form-group">
                <label htmlFor="phone">Phone *</label>
                <input
                  type="tel"
                  id="phone"
                  required
                  value={contactForm.phone}
                  onChange={(e) => setContactForm({...contactForm, phone: e.target.value})}
                />
              </div>
              <div className="form-group">
                <label htmlFor="message">Message *</label>
                <textarea
                  id="message"
                  rows="4"
                  required
                  value={contactForm.message}
                  onChange={(e) => setContactForm({...contactForm, message: e.target.value})}
                  placeholder="Tell us about your home financing needs..."
                ></textarea>
              </div>
              <button type="submit" className="btn btn-primary btn-block">
                Send Message
              </button>
              <p className="form-disclaimer">
                By submitting this form, you agree to be contacted regarding your inquiry.
              </p>
            </form>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="landing-footer">
        <div className="footer-content">
          <div className="footer-section">
            <h4>Quick Links</h4>
            <ul>
              <li><a href="#calculator">Mortgage Calculator</a></li>
              <li><a href="#contact">Get Pre-Qualified</a></li>
              <li><a href="#rates">Current Rates</a></li>
              <li><a href="#loans">Loan Programs</a></li>
            </ul>
          </div>
          <div className="footer-section">
            <h4>Resources</h4>
            <ul>
              <li><a href="#first-time">First-Time Buyers</a></li>
              <li><a href="#refinance">Refinancing Guide</a></li>
              <li><a href="#faq">FAQs</a></li>
              <li><a href="#blog">Blog</a></li>
            </ul>
          </div>
          <div className="footer-section">
            <h4>Legal</h4>
            <ul>
              <li><a href="#privacy">Privacy Policy</a></li>
              <li><a href="#terms">Terms of Service</a></li>
              <li><a href="#disclosures">Disclosures</a></li>
              <li><a href="#licensing">Licensing</a></li>
            </ul>
          </div>
          <div className="footer-section">
            <h4>Connect</h4>
            <ul>
              <li><a href="#facebook">Facebook</a></li>
              <li><a href="#linkedin">LinkedIn</a></li>
              <li><a href="#instagram">Instagram</a></li>
              <li><a href="#twitter">Twitter</a></li>
            </ul>
          </div>
        </div>
        <div className="footer-bottom">
          <p>© 2024 Your Mortgage Company. All rights reserved.</p>
          <p className="footer-legal">
            NMLS #123456 | Equal Housing Lender | Licensed in all 50 states
          </p>
          <p className="footer-disclaimer">
            All loans subject to credit approval. Rates and terms are subject to change without notice.
            This is not a commitment to lend or extend credit.
          </p>
        </div>
      </footer>
    </div>
  );
}

export default LandingPage;
