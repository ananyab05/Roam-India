-- Roam India: add attraction coverage and conservative transport access information.
-- Run once in your existing MySQL client. Safe to rerun; no data is dropped.
USE roam_india;
CREATE TABLE IF NOT EXISTS destination_transport (
    destination_id INT PRIMARY KEY,
    road_region VARCHAR(40) NOT NULL DEFAULT 'mainland',
    rail_access BOOLEAN NOT NULL DEFAULT FALSE,
    airport_access BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT fk_transport_destination FOREIGN KEY (destination_id) REFERENCES destinations(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS attraction_map_points (
    attraction_id INT PRIMARY KEY,
    latitude DOUBLE NOT NULL,
    longitude DOUBLE NOT NULL,
    source_url VARCHAR(500) NOT NULL,
    CONSTRAINT fk_map_attraction FOREIGN KEY (attraction_id) REFERENCES attractions(id)
) ENGINE=InnoDB;
START TRANSACTION;

INSERT IGNORE INTO attractions(destination_id,name,category,entry_fee,visit_time) VALUES
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Andaman and Nicobar Islands' AND d.name='Sri Vijaya Puram'),'Cellular Jail','history',NULL,NULL),
-- Corbyn's Cove: Ministry of Tourism, Incredible India; visit_time is an estimate.
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Andaman and Nicobar Islands' AND d.name='Sri Vijaya Puram'),'Corbyn''s Cove Beach','nature',NULL,1.5),
-- Rishikesh rafting: Uttarakhand Tourism; fee and duration are illustrative estimates.
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Uttarakhand' AND d.name='Rishikesh'),'Ganga river rafting (seasonal; licensed operator required)','adventure',1500,3.0),
-- Other adventure activities: see README sources; all prices/durations are illustrative.
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Himachal Pradesh' AND d.name='Manali'),'Solang Valley tandem paragliding (weather dependent; licensed operator)','adventure',3000,2.5),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='West Bengal' AND d.name='Darjeeling'),'Darjeeling tandem paragliding (weather dependent; licensed operator)','adventure',3500,2.5),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Goa' AND d.name='Margao'),'Colva Beach jet skiing (seasonal; licensed operator)','adventure',1500,1.5),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Andaman and Nicobar Islands' AND d.name='Sri Vijaya Puram'),'Corbyn''s Cove jet skiing (seasonal; licensed operator)','adventure',1500,1.5),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Andhra Pradesh' AND d.name='Visakhapatnam'),'RK Beach','nature',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Arunachal Pradesh' AND d.name='Tawang'),'Tawang Monastery','spiritual',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Assam' AND d.name='Guwahati'),'Kamakhya Temple','spiritual',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Bihar' AND d.name='Bodh Gaya'),'Mahabodhi Temple','spiritual',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Chandigarh' AND d.name='Chandigarh'),'Rock Garden','sightseeing',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Chhattisgarh' AND d.name='Jagdalpur'),'Chitrakote Falls (near Jagdalpur)','nature',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Dadra and Nagar Haveli and Daman and Diu' AND d.name='Diu'),'Diu Fort','history',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Haryana' AND d.name='Kurukshetra'),'Brahma Sarovar','spiritual',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Jammu and Kashmir' AND d.name='Srinagar'),'Dal Lake','nature',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Jharkhand' AND d.name='Deoghar'),'Baidyanath Temple','spiritual',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Kerala' AND d.name='Kochi'),'Fort Kochi','history',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Ladakh' AND d.name='Leh'),'Leh Palace','history',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Lakshadweep' AND d.name='Kavaratti'),'Kavaratti Lagoon','nature',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Manipur' AND d.name='Imphal'),'Kangla Fort','history',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Mizoram' AND d.name='Aizawl'),'Solomon''s Temple','spiritual',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Nagaland' AND d.name='Kohima'),'Kohima War Cemetery','history',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Puducherry' AND d.name='Puducherry'),'Promenade Beach','nature',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Tripura' AND d.name='Agartala'),'Ujjayanta Palace','history',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Uttarakhand' AND d.name='Dehradun'),'Robber''s Cave','nature',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Kerala' AND d.name='Munnar'),'Tea gardens','nature',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Himachal Pradesh' AND d.name='Shimla'),'Mall Road','sightseeing',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Rajasthan' AND d.name='Jodhpur'),'Mehrangarh Fort','history',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Uttar Pradesh' AND d.name='Lucknow'),'Bara Imambara','history',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='West Bengal' AND d.name='Kolkata'),'Victoria Memorial','history',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Karnataka' AND d.name='Bengaluru'),'Lalbagh Botanical Garden','nature',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Tamil Nadu' AND d.name='Chennai'),'Marina Beach','nature',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Madhya Pradesh' AND d.name='Bhopal'),'Upper Lake','nature',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Maharashtra' AND d.name='Pune'),'Shaniwar Wada','history',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Gujarat' AND d.name='Vadodara'),'Laxmi Vilas Palace','history',NULL,NULL),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Goa' AND d.name='Margao'),'Colva Beach (near Margao)','nature',NULL,NULL);

INSERT IGNORE INTO destination_transport(destination_id,road_region,rail_access,airport_access) VALUES
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Uttarakhand' AND d.name='Dehradun'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Uttarakhand' AND d.name='Mussoorie'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Uttarakhand' AND d.name='Rishikesh'),'mainland',1,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Uttarakhand' AND d.name='Haridwar'),'mainland',1,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Uttarakhand' AND d.name='Haldwani'),'mainland',1,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Uttarakhand' AND d.name='Nainital'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Uttarakhand' AND d.name='Almora'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Andhra Pradesh' AND d.name='Visakhapatnam'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Andhra Pradesh' AND d.name='Tirupati'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Arunachal Pradesh' AND d.name='Tawang'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Arunachal Pradesh' AND d.name='Itanagar'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Assam' AND d.name='Guwahati'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Assam' AND d.name='Kaziranga'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Bihar' AND d.name='Patna'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Bihar' AND d.name='Bodh Gaya'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Chhattisgarh' AND d.name='Raipur'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Chhattisgarh' AND d.name='Jagdalpur'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Goa' AND d.name='Panaji'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Goa' AND d.name='Margao'),'mainland',1,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Gujarat' AND d.name='Ahmedabad'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Gujarat' AND d.name='Vadodara'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Haryana' AND d.name='Kurukshetra'),'mainland',1,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Haryana' AND d.name='Gurugram'),'mainland',1,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Himachal Pradesh' AND d.name='Shimla'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Himachal Pradesh' AND d.name='Manali'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Jharkhand' AND d.name='Ranchi'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Jharkhand' AND d.name='Deoghar'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Karnataka' AND d.name='Bengaluru'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Karnataka' AND d.name='Mysuru'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Karnataka' AND d.name='Hampi'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Kerala' AND d.name='Kochi'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Kerala' AND d.name='Munnar'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Kerala' AND d.name='Alappuzha'),'mainland',1,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Madhya Pradesh' AND d.name='Bhopal'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Madhya Pradesh' AND d.name='Khajuraho'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Madhya Pradesh' AND d.name='Gwalior'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Maharashtra' AND d.name='Mumbai'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Maharashtra' AND d.name='Pune'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Maharashtra' AND d.name='Nashik'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Manipur' AND d.name='Imphal'),'mainland',0,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Meghalaya' AND d.name='Shillong'),'mainland',0,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Meghalaya' AND d.name='Sohra'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Mizoram' AND d.name='Aizawl'),'mainland',0,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Nagaland' AND d.name='Kohima'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Nagaland' AND d.name='Dimapur'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Odisha' AND d.name='Bhubaneswar'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Odisha' AND d.name='Puri'),'mainland',1,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Odisha' AND d.name='Konark'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Punjab' AND d.name='Amritsar'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Punjab' AND d.name='Ludhiana'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Rajasthan' AND d.name='Jaipur'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Rajasthan' AND d.name='Udaipur'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Rajasthan' AND d.name='Jodhpur'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Rajasthan' AND d.name='Jaisalmer'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Sikkim' AND d.name='Gangtok'),'mainland',0,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Sikkim' AND d.name='Pelling'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Tamil Nadu' AND d.name='Chennai'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Tamil Nadu' AND d.name='Madurai'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Tamil Nadu' AND d.name='Ooty'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Telangana' AND d.name='Hyderabad'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Telangana' AND d.name='Warangal'),'mainland',1,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Tripura' AND d.name='Agartala'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Uttar Pradesh' AND d.name='Agra'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Uttar Pradesh' AND d.name='Varanasi'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Uttar Pradesh' AND d.name='Lucknow'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Uttarakhand' AND d.name='Auli'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Uttarakhand' AND d.name='Bhimtal'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='West Bengal' AND d.name='Kolkata'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='West Bengal' AND d.name='Darjeeling'),'mainland',1,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Andaman and Nicobar Islands' AND d.name='Sri Vijaya Puram'),'andaman',0,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Chandigarh' AND d.name='Chandigarh'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Dadra and Nagar Haveli and Daman and Diu' AND d.name='Daman'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Dadra and Nagar Haveli and Daman and Diu' AND d.name='Diu'),'mainland',0,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Dadra and Nagar Haveli and Daman and Diu' AND d.name='Silvassa'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Delhi' AND d.name='New Delhi'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Jammu and Kashmir' AND d.name='Srinagar'),'mainland',0,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Jammu and Kashmir' AND d.name='Jammu'),'mainland',1,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Ladakh' AND d.name='Leh'),'mainland',0,1),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Ladakh' AND d.name='Kargil'),'mainland',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Lakshadweep' AND d.name='Kavaratti'),'lakshadweep',0,0),
((SELECT d.id FROM destinations d JOIN states s ON s.id=d.state_id WHERE s.name='Puducherry' AND d.name='Puducherry'),'mainland',1,1);

-- Approximate mapped sites with source provenance; do not invent missing locations.
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,26.985900,75.850700,'https://www.geonames.org/7303257/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Rajasthan' AND d.name='Jaipur' AND a.name='Amber Fort';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,26.923890,75.826670,'https://www.geonames.org/7303256/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Rajasthan' AND d.name='Jaipur' AND a.name='Hawa Mahal';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,24.576000,73.683000,'https://www.geonames.org/7778767/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Rajasthan' AND d.name='Udaipur' AND a.name='City Palace';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,27.175020,78.042070,'https://www.geonames.org/1255231/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Uttar Pradesh' AND d.name='Agra' AND a.name='Taj Mahal';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,27.179540,78.020830,'https://www.geonames.org/12689216/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Uttar Pradesh' AND d.name='Agra' AND a.name='Agra Fort';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,28.612850,77.229410,'https://www.geonames.org/6325513/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Delhi' AND d.name='New Delhi' AND a.name='India Gate';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,31.619910,74.876290,'https://www.geonames.org/1271037/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Punjab' AND d.name='Amritsar' AND a.name='Golden Temple';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,18.921880,72.834680,'https://www.geonames.org/6355196/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Maharashtra' AND d.name='Mumbai' AND a.name='Gateway of India';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,12.306210,76.657020,'https://www.geonames.org/7284522/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Karnataka' AND d.name='Mysuru' AND a.name='Mysore Palace';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,17.361380,78.480420,'https://www.geonames.org/10524241/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Telangana' AND d.name='Hyderabad' AND a.name='Charminar';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,9.919060,78.118800,'https://www.geonames.org/6618514/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Tamil Nadu' AND d.name='Madurai' AND a.name='Meenakshi Temple';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,19.887560,86.094480,'https://www.geonames.org/12173157/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Odisha' AND d.name='Konark' AND a.name='Sun Temple';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,26.996560,88.294410,'https://www.geonames.org/1254546/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='West Bengal' AND d.name='Darjeeling' AND a.name='Tiger Hill';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,27.331940,88.601940,'https://www.geonames.org/7602041/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Sikkim' AND d.name='Gangtok' AND a.name='Rumtek Monastery';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,30.752000,76.807000,'https://www.geonames.org/7284964/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Chandigarh' AND d.name='Chandigarh' AND a.name='Rock Garden';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,34.124010,74.866520,'https://www.geonames.org/1273640/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Jammu and Kashmir' AND d.name='Srinagar' AND a.name='Dal Lake';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,24.494630,86.704880,'https://www.geonames.org/1277779/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Jharkhand' AND d.name='Deoghar' AND a.name='Baidyanath Temple';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,12.948480,77.586570,'https://www.geonames.org/6692973/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Karnataka' AND d.name='Bengaluru' AND a.name='Lalbagh Botanical Garden';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,13.051390,80.283890,'https://www.geonames.org/1465649/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Tamil Nadu' AND d.name='Chennai' AND a.name='Marina Beach';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,30.103747,78.304872,'https://ukmrc.org/wp-content/uploads/2023/05/Feasibility-Report-Rishikesh-to-Neelkanth-Mahadev-Temple-Ropeway.pdf#page=85' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Uttarakhand' AND d.name='Rishikesh' AND a.name='Triveni Ghat';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,30.126361,78.329889,'https://commons.wikimedia.org/wiki/Category:Lakshman_Jhula_Bridge' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Uttarakhand' AND d.name='Rishikesh' AND a.name='Lakshman Jhula area';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,11.674944,92.752278,'https://whc.unesco.org/en/tentativelists/5888/' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Andaman and Nicobar Islands' AND d.name='Sri Vijaya Puram' AND a.name='Cellular Jail';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,11.644400,92.745800,'https://cgwb.gov.in/cgwbpnm/public/uploads/documents/16860545111615830419file.pdf#page=130' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Andaman and Nicobar Islands' AND d.name='Sri Vijaya Puram' AND a.name='Corbyn''s Cove Beach';
INSERT IGNORE INTO attraction_map_points(attraction_id,latitude,longitude,source_url) SELECT a.id,29.390889,79.455514,'https://commons.wikimedia.org/wiki/File:Naini_Lake1.jpg' FROM attractions a JOIN destinations d ON d.id=a.destination_id JOIN states s ON s.id=d.state_id WHERE s.name='Uttarakhand' AND d.name='Nainital' AND a.name='Naini Lake';
COMMIT;
SELECT COUNT(*) AS curated_destinations FROM destinations d WHERE EXISTS (SELECT 1 FROM attractions a WHERE a.destination_id=d.id);
SELECT COUNT(*) AS attractions FROM attractions;

SELECT COUNT(*) AS mapped_attractions FROM attraction_map_points;
