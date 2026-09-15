import { useState } from "react";
import axios from "axios";
import Navbar from "../components/Navbar";


function Prediction(){


const [form,setForm]=useState({

age:"",
sex:"",
cp:"",
trestbps:"",
chol:"",
fbs:"",
restecg:"",
thalach:"",
exang:"",
oldpeak:"",
slope:"",
ca:"",
thal:""

});


const [result,setResult]=useState("");



const handleChange=(e)=>{

setForm({

...form,

[e.target.name]:e.target.value

});

};



const predictDisease = async()=>{


console.log("Sending Data:");
console.log(form);


try{


const response = await axios.post(

"http://127.0.0.1:5000/predict",

{
    ...form,
    user_id: localStorage.getItem("user_id")
}

);


console.log("Response:");
console.log(response.data);


setResult(response.data.prediction);


}

catch(error){

console.log(error.response);

alert(error.response?.data?.error || "Prediction failed");

}


};




return(

<>


<Navbar/>


<div className="container mt-4">


<div className="card shadow p-4">


<h2 className="text-center mb-4">

Heart Disease Prediction

</h2>



<div className="row">



<div className="col-md-6">


<label>Age</label>

<input

className="form-control"

name="age"

type="number"

onChange={handleChange}

/>



<label>Gender</label>

<select

className="form-control"

name="sex"

onChange={handleChange}

>

<option value="">Select</option>

<option value="1">Male</option>

<option value="0">Female</option>

</select>



<label>Chest Pain Type</label>

<select

className="form-control"

name="cp"

onChange={handleChange}

>

<option value="">Select</option>

<option value="0">Typical Angina</option>

<option value="1">Atypical Angina</option>

<option value="2">Non Anginal Pain</option>

<option value="3">Asymptomatic</option>

</select>



<label>Resting Blood Pressure</label>

<input

className="form-control"

name="trestbps"

type="number"

onChange={handleChange}

/>



<label>Cholesterol</label>

<input

className="form-control"

name="chol"

type="number"

onChange={handleChange}

/>


</div>





<div className="col-md-6">



<label>Maximum Heart Rate</label>

<input

className="form-control"

name="thalach"

type="number"

onChange={handleChange}

/>



<label>Exercise Induced Angina</label>

<select

className="form-control"

name="exang"

onChange={handleChange}

>

<option value="">Select</option>

<option value="1">Yes</option>

<option value="0">No</option>

</select>




<label>Oldpeak</label>

<input

className="form-control"

name="oldpeak"

type="number"

step="0.1"

onChange={handleChange}

/>




<label>Number of Major Vessels</label>

<input

className="form-control"

name="ca"

type="number"

onChange={handleChange}

/>



<label>Thal</label>

<select

className="form-control"

name="thal"

onChange={handleChange}

>

<option value="">Select</option>

<option value="1">Normal</option>

<option value="2">Fixed Defect</option>

<option value="3">Reversible Defect</option>

</select>


</div>



</div>



<button

className="btn btn-danger w-100 mt-4"

onClick={predictDisease}

>

Predict Heart Disease Risk

</button>




{

result &&

<div className="alert alert-warning text-center mt-4">


<h3>

{result}

</h3>


</div>


}



</div>


</div>


</>


);


}


export default Prediction;