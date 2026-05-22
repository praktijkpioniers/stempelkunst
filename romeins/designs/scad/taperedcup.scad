$fn=180;

module taperedcup() {
    difference() {
        cylinder (r1=30,r2=30, h=30);
        translate ([0,0,-0.1])
            cylinder (r1=25.2, r2=27.5, h=35);
        
    }
    
}


taperedcup();