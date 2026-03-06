class OBDService {
  constructor() { 
    this.isMockMode = true; 
  }
  
  startPolling(...args) {
    // Search through the arguments to find the actual function
    const actualCallback = args.find(arg => typeof arg === 'function');
    
    this.interval = setInterval(() => {
      if (actualCallback) {
        actualCallback({ 
          rpm: Math.floor(Math.random() * 1000) + 2000, 
          speedKph: Math.floor(Math.random() * 20) + 40, 
          throttlePct: 20 
        });
      }
    }, 1000);
  }
  
  stopPolling() { 
    clearInterval(this.interval); 
  }
  
  async sendCommand(cmd) { 
    return "MOCK_OK"; 
  }
}
export default new OBDService();
